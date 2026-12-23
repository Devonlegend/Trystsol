use anchor_lang::prelude::*;
use anchor_lang::system_program;

use crate::{
    constants::*,
    error::RegistryError,
    state::{
        Campaign, CampaignStatus, Contribution, Milestone, MilestoneStatus, Project, Registry,
        ReleaseApproval, Reviewer, Tranche, TrancheArg,
    },
};

/// Devnet-only sandbox: supporters pledge Devnet SOL into a campaign vault.
/// Keep-what-you-raise: verified milestones release pro-rata from the vault
/// (one tranche per milestone) after the milestone's reviewers approve the
/// release (M-of-N on-chain approvals). A 2% platform fee is taken on release.
/// Rejected milestones allow founder resubmission, supporter refund votes, or
/// an admin decision to open refunds.
#[derive(Accounts)]
#[instruction(campaign_id: [u8; 16])]
pub struct CreateCampaign<'info> {
    #[account(mut)]
    pub authority: Signer<'info>,
    #[account(has_one = authority)]
    pub project: Account<'info, Project>,
    #[account(seeds = [REGISTRY_SEED], bump = registry.bump)]
    pub registry: Account<'info, Registry>,
    #[account(
        init,
        payer = authority,
        space = 8 + Campaign::INIT_SPACE,
        seeds = [CAMPAIGN_SEED, campaign_id.as_ref()],
        bump
    )]
    pub campaign: Account<'info, Campaign>,
    pub system_program: Program<'info, System>,
}

pub fn create_campaign(
    ctx: Context<CreateCampaign>,
    campaign_id: [u8; 16],
    goal_lamports: u64,
    deadline: i64,
    tranches: Vec<TrancheArg>,
) -> Result<()> {
    require!(campaign_id != [0u8; 16], RegistryError::InvalidIdentifier);
    require!(goal_lamports > 0, RegistryError::GoalMismatch);
    let now = Clock::get()?.unix_timestamp;
    require!(deadline > now, RegistryError::ContributionClosed);
    require!(
        !tranches.is_empty() && tranches.len() <= MAX_TRANCHES,
        RegistryError::InvalidTranches
    );
    require!(
        ctx.remaining_accounts.len() == tranches.len(),
        RegistryError::InvalidTranches
    );

    let mut total: u64 = 0;
    let mut stored: Vec<Tranche> = Vec::with_capacity(tranches.len());
    for (arg, info) in tranches.iter().zip(ctx.remaining_accounts.iter()) {
        require!(arg.amount > 0, RegistryError::InvalidTranches);
        require!(info.owner == &crate::ID, RegistryError::MilestoneMismatch);
        let milestone = Account::<Milestone>::try_from(info)?;
        require_keys_eq!(
            milestone.project,
            ctx.accounts.project.key(),
            RegistryError::MilestoneMismatch
        );
        require_keys_eq!(info.key(), arg.milestone, RegistryError::MilestoneMismatch);
        total = total
            .checked_add(arg.amount)
            .ok_or(RegistryError::MathOverflow)?;
        stored.push(Tranche {
            milestone: arg.milestone,
            amount: arg.amount,
            released: false,
            release_approvals: 0,
        });
    }
    require!(total == goal_lamports, RegistryError::GoalMismatch);

    let campaign = &mut ctx.accounts.campaign;
    campaign.project = ctx.accounts.project.key();
    campaign.founder = ctx.accounts.authority.key();
    campaign.fee_recipient = ctx.accounts.registry.admin;
    campaign.goal_lamports = goal_lamports;
    campaign.total_raised = 0;
    campaign.total_released = 0;
    campaign.total_fees = 0;
    campaign.refund_votes = 0;
    campaign.refund_pool = 0;
    campaign.deadline = deadline;
    campaign.tranches = stored;
    campaign.status = CampaignStatus::Active;
    campaign.created_at = now;
    campaign.bump = ctx.bumps.campaign;
    Ok(())
}

#[derive(Accounts)]
#[instruction(campaign_id: [u8; 16])]
pub struct Contribute<'info> {
    #[account(mut)]
    pub contributor: Signer<'info>,
    #[account(
        mut,
        seeds = [CAMPAIGN_SEED, campaign_id.as_ref()],
        bump = campaign.bump
    )]
    pub campaign: Account<'info, Campaign>,
    #[account(
        init_if_needed,
        payer = contributor,
        space = 8 + Contribution::INIT_SPACE,
        seeds = [CONTRIBUTION_SEED, campaign.key().as_ref(), contributor.key().as_ref()],
        bump
    )]
    pub contribution: Account<'info, Contribution>,
    /// CHECK: Vault PDA that holds Devnet SOL for this campaign.
    #[account(
        mut,
        seeds = [VAULT_SEED, campaign.key().as_ref()],
        bump
    )]
    pub vault: UncheckedAccount<'info>,
    pub system_program: Program<'info, System>,
}

pub fn contribute(ctx: Context<Contribute>, campaign_id: [u8; 16], amount: u64) -> Result<()> {
    require!(amount > 0, RegistryError::ContributionAmountZero);
    let now = Clock::get()?.unix_timestamp;
    let campaign = &mut ctx.accounts.campaign;
    require!(
        campaign.status == CampaignStatus::Active,
        RegistryError::CampaignNotActive
    );
    require!(now <= campaign.deadline, RegistryError::ContributionClosed);
    let _ = campaign_id;
    let next_total = campaign
        .total_raised
        .checked_add(amount)
        .ok_or(RegistryError::MathOverflow)?;
    require!(next_total <= campaign.goal_lamports, RegistryError::GoalMismatch);

    let contribution = &mut ctx.accounts.contribution;
    if contribution.amount == 0 {
        contribution.campaign = campaign.key();
        contribution.contributor = ctx.accounts.contributor.key();
        contribution.claimed = false;
        contribution.voted_refund = false;
        contribution.bump = ctx.bumps.contribution;
    } else {
        require_keys_eq!(
            contribution.campaign,
            campaign.key(),
            RegistryError::MilestoneMismatch
        );
        require_keys_eq!(
            contribution.contributor,
            ctx.accounts.contributor.key(),
            RegistryError::MilestoneMismatch
        );
    }
    contribution.amount = contribution
        .amount
        .checked_add(amount)
        .ok_or(RegistryError::MathOverflow)?;
    campaign.total_raised = next_total;

    system_program::transfer(
        CpiContext::new(
            system_program::ID,
            system_program::Transfer {
                from: ctx.accounts.contributor.to_account_info(),
                to: ctx.accounts.vault.to_account_info(),
            },
        ),
        amount,
    )?;
    Ok(())
}

/// A reviewer assigned to the tranche's milestone approves releasing the tranche.
/// Once `milestone.required_approvals` reviewers have approved, `release_tranche`
/// can execute. Each reviewer can approve a tranche once (PDA uniqueness).
#[derive(Accounts)]
#[instruction(campaign_id: [u8; 16], tranche_index: u8)]
pub struct ApproveRelease<'info> {
    #[account(mut)]
    pub reviewer_wallet: Signer<'info>,
    #[account(seeds = [REGISTRY_SEED], bump = registry.bump)]
    pub registry: Account<'info, Registry>,
    #[account(
        seeds = [REVIEWER_SEED, registry.key().as_ref(), reviewer_wallet.key().as_ref()],
        bump = reviewer.bump
    )]
    pub reviewer: Account<'info, Reviewer>,
    #[account(
        mut,
        seeds = [CAMPAIGN_SEED, campaign_id.as_ref()],
        bump = campaign.bump
    )]
    pub campaign: Account<'info, Campaign>,
    pub milestone: Account<'info, Milestone>,
    #[account(
        init,
        payer = reviewer_wallet,
        space = 8 + ReleaseApproval::INIT_SPACE,
        seeds = [
            RELEASE_APPROVAL_SEED,
            campaign.key().as_ref(),
            milestone.key().as_ref(),
            reviewer_wallet.key().as_ref()
        ],
        bump
    )]
    pub release_approval: Account<'info, ReleaseApproval>,
    pub system_program: Program<'info, System>,
}

pub fn approve_release(
    ctx: Context<ApproveRelease>,
    campaign_id: [u8; 16],
    tranche_index: u8,
) -> Result<()> {
    let _ = campaign_id;
    let wallet = ctx.accounts.reviewer_wallet.key();
    require!(ctx.accounts.reviewer.active, RegistryError::ReviewerInactive);
    require_keys_eq!(ctx.accounts.reviewer.wallet, wallet, RegistryError::ReviewerMismatch);
    let campaign_key = ctx.accounts.campaign.key();
    let campaign = &mut ctx.accounts.campaign;
    require!(
        campaign.status == CampaignStatus::Active,
        RegistryError::CampaignNotActive
    );
    let index = tranche_index as usize;
    require!(index < campaign.tranches.len(), RegistryError::InvalidTranche);
    let tranche = campaign.tranches[index];
    require!(!tranche.released, RegistryError::InvalidTranche);

    let milestone = &ctx.accounts.milestone;
    require_keys_eq!(milestone.key(), tranche.milestone, RegistryError::MilestoneMismatch);
    require_keys_eq!(milestone.project, campaign.project, RegistryError::MilestoneMismatch);
    require!(
        milestone.status == MilestoneStatus::Verified,
        RegistryError::MilestoneNotVerified
    );
    require!(
        milestone.round >= 1
            && milestone.required_approvals >= 1
            && milestone.approvals >= milestone.required_approvals,
        RegistryError::MilestoneNotVerified
    );
    require!(
        milestone.assigned_reviewers.contains(&wallet),
        RegistryError::ReviewerNotAssigned
    );
    require!(
        tranche.release_approvals < milestone.required_approvals,
        RegistryError::ReleaseAlreadyApproved
    );

    let approval = &mut ctx.accounts.release_approval;
    approval.campaign = campaign_key;
    approval.tranche_index = tranche_index;
    approval.reviewer = wallet;
    approval.bump = ctx.bumps.release_approval;

    campaign.tranches[index].release_approvals = tranche
        .release_approvals
        .checked_add(1)
        .ok_or(RegistryError::MathOverflow)?;
    Ok(())
}

#[derive(Accounts)]
#[instruction(campaign_id: [u8; 16])]
pub struct ReleaseTranche<'info> {
    #[account(mut)]
    pub caller: Signer<'info>,
    #[account(
        mut,
        seeds = [CAMPAIGN_SEED, campaign_id.as_ref()],
        bump = campaign.bump
    )]
    pub campaign: Account<'info, Campaign>,
    pub milestone: Account<'info, Milestone>,
    /// CHECK: Receives the net tranche. Must be the campaign founder.
    #[account(
        mut,
        address = campaign.founder @ RegistryError::UnauthorizedAdmin
    )]
    pub founder: UncheckedAccount<'info>,
    /// CHECK: Receives the 2% platform fee. Snapshot of registry admin at creation.
    #[account(
        mut,
        address = campaign.fee_recipient @ RegistryError::InvalidFeeRecipient
    )]
    pub fee_recipient: UncheckedAccount<'info>,
    /// CHECK: Vault PDA holding the campaign lamports.
    #[account(
        mut,
        seeds = [VAULT_SEED, campaign.key().as_ref()],
        bump
    )]
    pub vault: UncheckedAccount<'info>,
    pub system_program: Program<'info, System>,
}

pub fn release_tranche(
    ctx: Context<ReleaseTranche>,
    campaign_id: [u8; 16],
    tranche_index: u8,
) -> Result<()> {
    let _ = campaign_id;
    let campaign_key = ctx.accounts.campaign.key();
    let campaign = &mut ctx.accounts.campaign;
    require!(
        campaign.status == CampaignStatus::Active,
        RegistryError::CampaignNotActive
    );
    let index = tranche_index as usize;
    require!(index < campaign.tranches.len(), RegistryError::InvalidTranche);
    let tranche = campaign.tranches[index];
    require!(!tranche.released, RegistryError::InvalidTranche);
    require!(tranche.amount > 0, RegistryError::InvalidTranche);

    let milestone = &ctx.accounts.milestone;
    require_keys_eq!(milestone.key(), tranche.milestone, RegistryError::MilestoneMismatch);
    require_keys_eq!(milestone.project, campaign.project, RegistryError::MilestoneMismatch);
    require!(
        milestone.status == MilestoneStatus::Verified,
        RegistryError::MilestoneNotVerified
    );
    require!(
        milestone.round >= 1
            && milestone.required_approvals >= 1
            && milestone.approvals >= milestone.required_approvals,
        RegistryError::MilestoneNotVerified
    );
    require!(
        tranche.release_approvals >= milestone.required_approvals,
        RegistryError::ReleaseNotApproved
    );

    let vault_info = ctx.accounts.vault.to_account_info();
    let founder_info = ctx.accounts.founder.to_account_info();
    let fee_info = ctx.accounts.fee_recipient.to_account_info();
    let vault_balance = vault_info.lamports();
    require!(vault_balance > 0, RegistryError::VaultEmpty);

    // Keep-what-you-raise: scale this tranche against whatever is in the vault
    // versus the remaining unreleased tranche budget. The last tranche sweeps.
    let remaining_total: u128 = campaign
        .tranches
        .iter()
        .filter(|item| !item.released)
        .map(|item| item.amount as u128)
        .sum();
    let remaining_count = campaign.tranches.iter().filter(|item| !item.released).count();
    require!(remaining_total > 0, RegistryError::MathOverflow);
    let release_amount: u64 = if remaining_count == 1 {
        vault_balance
    } else {
        ((vault_balance as u128)
            .checked_mul(tranche.amount as u128)
            .ok_or(RegistryError::MathOverflow)?
            / remaining_total) as u64
    };
    require!(release_amount > 0, RegistryError::VaultEmpty);
    let fee_amount = ((release_amount as u128)
        .checked_mul(PLATFORM_FEE_BPS as u128)
        .ok_or(RegistryError::MathOverflow)?
        / BPS_DENOMINATOR as u128) as u64;
    let net_amount = release_amount
        .checked_sub(fee_amount)
        .ok_or(RegistryError::MathOverflow)?;

    campaign.tranches[index].released = true;
    campaign.total_released = campaign
        .total_released
        .checked_add(release_amount)
        .ok_or(RegistryError::MathOverflow)?;
    campaign.total_fees = campaign
        .total_fees
        .checked_add(fee_amount)
        .ok_or(RegistryError::MathOverflow)?;
    if remaining_count == 1 {
        campaign.status = CampaignStatus::Completed;
    }

    let vault_seeds: &[&[u8]] = &[VAULT_SEED, campaign_key.as_ref(), &[ctx.bumps.vault]];
    if fee_amount > 0 {
        system_program::transfer(
            CpiContext::new_with_signer(
                system_program::ID,
                system_program::Transfer {
                    from: vault_info.clone(),
                    to: fee_info,
                },
                &[vault_seeds],
            ),
            fee_amount,
        )?;
    }
    if net_amount > 0 {
        system_program::transfer(
            CpiContext::new_with_signer(
                system_program::ID,
                system_program::Transfer {
                    from: vault_info,
                    to: founder_info,
                },
                &[vault_seeds],
            ),
            net_amount,
        )?;
    }
    Ok(())
}

/// A supporter votes (weighted by their contribution) to refund the remaining
/// vault after a milestone in the campaign was Rejected. A strict majority of
/// contributed weight opens refunds for everyone.
#[derive(Accounts)]
#[instruction(campaign_id: [u8; 16], tranche_index: u8)]
pub struct VoteRefund<'info> {
    pub contributor: Signer<'info>,
    #[account(
        mut,
        seeds = [CAMPAIGN_SEED, campaign_id.as_ref()],
        bump = campaign.bump
    )]
    pub campaign: Account<'info, Campaign>,
    pub milestone: Account<'info, Milestone>,
    #[account(
        mut,
        seeds = [CONTRIBUTION_SEED, campaign.key().as_ref(), contributor.key().as_ref()],
        bump = contribution.bump
    )]
    pub contribution: Account<'info, Contribution>,
}

pub fn vote_refund(
    ctx: Context<VoteRefund>,
    campaign_id: [u8; 16],
    tranche_index: u8,
) -> Result<()> {
    let _ = campaign_id;
    let campaign = &mut ctx.accounts.campaign;
    require!(
        campaign.status == CampaignStatus::Active,
        RegistryError::RefundVoteNotAllowed
    );
    let index = tranche_index as usize;
    require!(index < campaign.tranches.len(), RegistryError::InvalidTranche);
    let tranche = campaign.tranches[index];
    require!(!tranche.released, RegistryError::InvalidTranche);
    let milestone = &ctx.accounts.milestone;
    require_keys_eq!(milestone.key(), tranche.milestone, RegistryError::MilestoneMismatch);
    require_keys_eq!(milestone.project, campaign.project, RegistryError::MilestoneMismatch);
    require!(
        milestone.status == MilestoneStatus::Rejected,
        RegistryError::MilestoneNotRejected
    );

    let contribution = &mut ctx.accounts.contribution;
    require_keys_eq!(
        contribution.campaign,
        campaign.key(),
        RegistryError::MilestoneMismatch
    );
    require_keys_eq!(
        contribution.contributor,
        ctx.accounts.contributor.key(),
        RegistryError::MilestoneMismatch
    );
    require!(!contribution.claimed, RegistryError::AlreadyRefunded);
    require!(!contribution.voted_refund, RegistryError::AlreadyVoted);
    contribution.voted_refund = true;

    campaign.refund_votes = campaign
        .refund_votes
        .checked_add(contribution.amount)
        .ok_or(RegistryError::MathOverflow)?;
    if campaign.total_raised > 0
        && (campaign.refund_votes as u128) * 2 > campaign.total_raised as u128
    {
        campaign.refund_pool = campaign
            .total_raised
            .checked_sub(campaign.total_released)
            .ok_or(RegistryError::MathOverflow)?;
        campaign.status = CampaignStatus::Refunding;
    }
    Ok(())
}

/// Registry admin can open refunds for the remaining vault when a milestone is
/// Rejected, without waiting for a supporter vote.
#[derive(Accounts)]
#[instruction(campaign_id: [u8; 16], tranche_index: u8)]
pub struct AdminOpenRefunds<'info> {
    pub admin: Signer<'info>,
    #[account(
        seeds = [REGISTRY_SEED],
        bump = registry.bump,
        has_one = admin @ RegistryError::UnauthorizedAdmin
    )]
    pub registry: Account<'info, Registry>,
    #[account(
        mut,
        seeds = [CAMPAIGN_SEED, campaign_id.as_ref()],
        bump = campaign.bump
    )]
    pub campaign: Account<'info, Campaign>,
    pub milestone: Account<'info, Milestone>,
}

pub fn admin_open_refunds(
    ctx: Context<AdminOpenRefunds>,
    campaign_id: [u8; 16],
    tranche_index: u8,
) -> Result<()> {
    let _ = campaign_id;
    let campaign = &mut ctx.accounts.campaign;
    require!(
        campaign.status == CampaignStatus::Active,
        RegistryError::CampaignNotActive
    );
    let index = tranche_index as usize;
    require!(index < campaign.tranches.len(), RegistryError::InvalidTranche);
    let tranche = campaign.tranches[index];
    require!(!tranche.released, RegistryError::InvalidTranche);
    let milestone = &ctx.accounts.milestone;
    require_keys_eq!(milestone.key(), tranche.milestone, RegistryError::MilestoneMismatch);
    require_keys_eq!(milestone.project, campaign.project, RegistryError::MilestoneMismatch);
    require!(
        milestone.status == MilestoneStatus::Rejected,
        RegistryError::MilestoneNotRejected
    );
    campaign.refund_pool = campaign
        .total_raised
        .checked_sub(campaign.total_released)
        .ok_or(RegistryError::MathOverflow)?;
    campaign.status = CampaignStatus::Refunding;
    Ok(())
}

#[derive(Accounts)]
#[instruction(campaign_id: [u8; 16])]
pub struct Refund<'info> {
    #[account(mut)]
    pub contributor: Signer<'info>,
    #[account(
        mut,
        seeds = [CAMPAIGN_SEED, campaign_id.as_ref()],
        bump = campaign.bump
    )]
    pub campaign: Account<'info, Campaign>,
    #[account(
        mut,
        seeds = [CONTRIBUTION_SEED, campaign.key().as_ref(), contributor.key().as_ref()],
        bump = contribution.bump
    )]
    pub contribution: Account<'info, Contribution>,
    /// CHECK: Vault PDA holding the campaign lamports.
    #[account(
        mut,
        seeds = [VAULT_SEED, campaign.key().as_ref()],
        bump
    )]
    pub vault: UncheckedAccount<'info>,
    pub system_program: Program<'info, System>,
}

pub fn refund(ctx: Context<Refund>, campaign_id: [u8; 16]) -> Result<()> {
    let _ = campaign_id;
    let campaign_key = ctx.accounts.campaign.key();
    let campaign = &mut ctx.accounts.campaign;
    require!(
        campaign.status == CampaignStatus::Refunding,
        RegistryError::CampaignNotRefunding
    );
    let contribution = &mut ctx.accounts.contribution;
    require!(!contribution.claimed, RegistryError::AlreadyRefunded);
    require_keys_eq!(contribution.campaign, campaign_key, RegistryError::MilestoneMismatch);
    require_keys_eq!(
        contribution.contributor,
        ctx.accounts.contributor.key(),
        RegistryError::MilestoneMismatch
    );
    require!(campaign.total_raised > 0, RegistryError::MathOverflow);

    let refund_amount = ((contribution.amount as u128)
        .checked_mul(campaign.refund_pool as u128)
        .ok_or(RegistryError::MathOverflow)?
        / campaign.total_raised as u128) as u64;
    contribution.claimed = true;

    let vault_info = ctx.accounts.vault.to_account_info();
    let payable = refund_amount.min(vault_info.lamports());
    let vault_seeds: &[&[u8]] = &[VAULT_SEED, campaign_key.as_ref(), &[ctx.bumps.vault]];
    if payable > 0 {
        system_program::transfer(
            CpiContext::new_with_signer(
                system_program::ID,
                system_program::Transfer {
                    from: vault_info,
                    to: ctx.accounts.contributor.to_account_info(),
                },
                &[vault_seeds],
            ),
            payable,
        )?;
    }
    Ok(())
}
