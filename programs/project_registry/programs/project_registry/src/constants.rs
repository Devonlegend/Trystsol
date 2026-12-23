pub const REGISTRY_SEED: &[u8] = b"registry";
pub const REVIEWER_SEED: &[u8] = b"reviewer";
pub const PROJECT_SEED: &[u8] = b"project";
pub const MILESTONE_SEED: &[u8] = b"milestone";
pub const VERIFICATION_SEED: &[u8] = b"verification";
pub const CRITERIA_SEED: &[u8] = b"criteria";
pub const CAMPAIGN_SEED: &[u8] = b"campaign";
pub const CONTRIBUTION_SEED: &[u8] = b"contribution";
pub const VAULT_SEED: &[u8] = b"vault";
pub const RELEASE_APPROVAL_SEED: &[u8] = b"release_approval";

pub const SCHEMA_VERSION: u16 = 1;
pub const MAX_REVIEWERS: usize = 5;
pub const MAX_TRANCHES: usize = 5;
pub const MAX_URI_LEN: usize = 128;
pub const PLATFORM_FEE_BPS: u64 = 200;
pub const BPS_DENOMINATOR: u64 = 10_000;
