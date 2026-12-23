# TrystSol: Pitch Pack

**Tagline:** Proof, then funding.  
**One-liner:** TrystSol is where Solana builders prove what they've actually shipped and everyday supporters back them with milestone-gated funding: receipts first, funds unlocked tranche by tranche only as reviewers verify the work.

**Positioning:** Information only. Not investment advice. No scores, no rankings, no safety ratings, no trading execution, and no custody of real-value funds. The milestone-gated funding loop is a Devnet test-mode sandbox with valueless test SOL only (ADR-0025).

---

## 1. Why now (market context)

- A study of **100,000 Solana main-DEX token launches in H1 2025** flagged roughly **76,000 as rugs**, with at least **$151M** taken from buyers. Source: [MemeTools: Rug pulls, bundles, snipers and drainers](https://memetools.io/news/how-memecoin-scams-work).
- Solidus Labs reported **98.6% of 7M+ Pump.fun launches** ended as pump-and-dumps by its definition. Definitions vary; the pattern is consistent.
- Launchpad volume is concentrated: **Pump.fun** dominates (~80–90%+ of fees/volume in late 2026), while **Meteora DBC** is infrastructure behind Jupiter Studio, Believe, Moonshot and others.
- Existing risk tools are everywhere (RugCheck, Bubblemaps, GMGN, DexScreener, Birdeye, SolSniffer, DeFade), but their scores are not on a common scale, can contradict each other, and can produce false positives (research has documented extreme tools misclassifying mainstream stablecoins). Even MemeTools’ field guide says: **“Treat RugCheck as a filter, not a verdict. A clean report is a maybe.”**

**The wedge:** Score tools mostly inspect the mint and holders. They do not prove whether the team is real, whether they ship, what they promised, and whether reality matches the claim. TrystSol does that with sourced facts, declared-vs-observed comparisons, human review, and on-chain receipts.

---

## 2. Positioning vs alternatives

| Alternative | What it does | What it misses | TrystSol’s difference |
|---|---|---|---|
| RugCheck / SolSniffer / DeFade | Risk score + flag list | Opaque scores, inconsistent scales, no delivery record | Facts with source/time/caveat; no score; “unknown” is not clean |
| Bubblemaps / GMGN | Wallet clusters, holder maps, trading tags | Visual/lead signals, not a formal record of claims or delivery | Declared wallet labels + reviewer receipts + project records |
| DexScreener / Birdeye / GeckoTerminal | Market data, liquidity, charts | Market activity ≠ shipped work or honest claims | We link out to them for market action and focus on pre-trade facts and proof |
| Pump.fun / Jupiter Studio / Believe | Launch + bonding curve / trading | Incentivized by launch volume; not independent proof | Provider-neutral Devnet launch pilot; evidence + review live in the same record |
| Auditors / KYC firms | Deep code/identity review | Expensive, narrow scope, often opaque to regular users | Continuous milestone evidence, lightweight declarations, public receipts |

---

## 3. The idea in one slide

Separate three things everyone else mixes together:

1. **Declared**: what the founder says (tokenomics, bucket wallets, labels, roadmap, vesting).
2. **Observed**: what public chain data and sources show (authorities, Token-2022 extensions, metadata mutability, holders, balances, GitHub, deployments).
3. **Reviewed**: what independent reviewers verified against immutable criteria, with wallet, conflict declaration, evidence hash, timestamp and on-chain transcript.

No composite score. No “safe/unsafe” badge. Every claim has a source, time and visible caveat.

---

## 4. What is real today (be precise)

**Live on Devnet / locally:**
- Anchor registry program `CThoKseeGQf6wN4jVADhLm549Nw89rsNL8p684iTK8BB`: 6 PDAs, 17 instructions, 19 LiteSVM tests, unaudited, Devnet only.
- SIWS wallet auth; two-step project authority; R≥2 reviewer verdicts; append-only conflict declarations, reviews, disputes, audit logs.
- Structured criteria specs (schema 1) with canonical hash; append-only shadow evaluation; opt-in automated attestors with threshold and separate signer process.
- Deterministic Proof Engine: GitHub, Solana, document, deployment checks; SSRF guard; stored evidence uploads (magic-byte sniffing, SHA-256, private staging, public after submission).
- Project Pulse (6h observations), public decision pages, Builder Passport, declared treasury, wallet labels, declared tokenomics verification, escrow detection (Jupiter Lock decoded; Streamflow/Squads identified).
- Launch pre-flight on **Devnet and Mainnet (read-only)**: authorities, Token-2022 extensions, metadata mutability, supply/decimals, holder concentration, wallet funding/history, transaction decode; tables + plain-language “In short” analysis + “At a glance” summary; external links to Jupiter, DexScreener, Birdeye, Solscan, GeckoTerminal, Solana Explorer.
- Public `/explore` page (no wallet required); one-box `/preflight` with Devnet/Mainnet toggle.
- **Milestone-gated funding sandbox (Devnet, test SOL only, keep-what-you-raise, 2% fee on released tranches):** founder campaign creation at `/dashboard/campaigns` with an optional link to a confirmed Devnet token launch; public funding panel on project pages; supporters pledge into an on-chain vault; releases scale pro-rata from the vault once the linked milestone is Verified on-chain **and** its reviewers approve release on-chain (M-of-N reviewer multisig via `approve_release`). A Rejected milestone allows founder resubmission, a contribution-weighted supporter vote to open refunds, or an admin decision to open refunds. Seven new on-chain instructions in the Devnet-upgraded registry program (24 total), `apps.funding` backend with signed intents, and UI. No real funds.
- Devnet launch adapter: provider-neutral LaunchProvider, Meteora DBC via Node `launch-bridge`; server builds unsigned tx, founder signs with wallet + client-side base-mint keypair, bridge submits/confirms; automatic token metadata JSON at `/api/launches/<id>/metadata.json`.
- Verified Devnet launch: mint `2yjDm4dS2himRwi4Xg1TrJu2t8MpUkjy45UYo1PrvCzM`, pool `J9STbbDoHnWzvrjoi7WbY4aQas8RmCaLMXiWQgcnc22a`, config `12kE9mqwHiL8o1apce1JwAv8TGssrDj1npALmpYjdQ9H`; transaction `6pN59vCyJM5WdabZgg5YVCtT7Ft2C5gKwd8oRb7cDtuy4No34EmBeXPjiK1VErEUTSUaVn2ksefd4Y25oRaQNTE`.
- **262 backend tests**, 5 launch-bridge tests, web build green; Compose stack healthy.

**Deliberately not built / not claimed:**
- No real-money custody, real-value escrow, payments, token sales, public fundraising or trading execution. Devnet sandbox escrow holds valueless test SOL only.
- No Mainnet launch/trading; Jupiter Studio / Gate S remains unresolved (mainnet-focused Beta, Devnet support undocumented, third-party terms missing).
- No score, ranking or safety verdict (ADR-0018).
- No malware scanning for uploads yet; local media storage.
- No audited program, no multisig, no Mainnet deployment.
- No public traction yet: this is a Devnet pilot and workshop demo; be honest.

---

## 5. Story arc (5-minute pitch)

1. **Hook:** “Solana made launching a token cost $5 and five minutes. That’s the problem. In one 2025 study, ~76,000 of 100,000 new Solana tokens were flagged as rugs. But the deeper issue isn’t only malicious code: nobody can tell who is actually building, what they promised, and whether reality matches the claim.”
2. **Villain:** Screenshot traction, anonymous promises, contradictory risk scores, “clean” reports that aren’t clean, and real builders with no portable proof.
3. **Turn:** “Don’t ask for one more score. Separate what was declared, what was observed, and what was reviewed.”
4. **Proof:** Live demo: Explore (no wallet) → project record with on-chain reviewer verdicts + evidence → Mainnet preflight tables + plain-language analysis → Devnet tokenomics declared vs observed → external market links.
5. **End:** “We don’t custody, trade, score or advise. We publish receipts: declared, observed, reviewed, with sources and timestamps. **Proof, not promises.**”
6. **Ask:** Design partners (founders/launchpads/wallets), reviewer network, workshop pilot; next up: distribution integrations + Mainnet read-only API + stronger attestor ops.

### 30-second elevator
> “Solana lets anyone launch a token in minutes. Most new tokens end badly, and existing tools are black-box risk scores that can’t tell you whether the team actually ships. TrystSol is a proof layer: preflight gives you sourced facts about a token or wallet; project records show milestone evidence reviewed by independent wallets and anchored on Solana; declared tokenomics is compared against observed balances. Facts, not scores. Receipts, not promises. No custody, no trading, no advice.”

---

## 6. How everything links from pre-flight

```
Regular user (no wallet)
  /explore → /projects/<slug> → /preflight?chain=mainnet&mint=<mint>
      → observed facts + “In short” analysis + At a glance
      → external click-out: Jupiter / DexScreener / Birdeye /
        Solscan / GeckoTerminal / Solana Explorer

Preflight with project slug + mint
  → joins approved project label + active tokenomics plan
  → compares declared buckets with observed token balances
  → detects escrow programs (Jupiter Lock decoded)
  → links back to project record

Founder
  dashboard → approve project + on-chain register + accept authority
  → admin publishes structured criteria hash on-chain
  → roadmap + milestone (frozen criteria spec/hash)
  → reviewers assigned on-chain (R ≥ 2)
  → evidence uploaded (sniffed, SHA-256, stored)
  → signed intent confirms submission on-chain
  → Proof Engine + shadow criteria eval (+ opt-in auto attestors)
  → reviewer conflict declaration + verify/reject on-chain
  → indexer sync → public record, Passport, Pulse, Explore

Launch (Devnet pilot)
  /launch name/symbol/description → automatic metadata JSON
  → browser base-mint keypair
  → unsigned Meteora DBC tx built by bridge
  → wallet + mint sign → bridge submits/confirms
  → project.devnet_token_mint set
  → project page links into preflight + tokenomics prefilled
```

**Why pre-flight is the front door:** useful in 10 seconds, no wallet needed, and every result links deeper into proof (project record, labels, tokenomics) and outward to where users act (Jupiter, DexScreener, explorers). The project record is the retention layer; the launch adapter is the founder-onboarding loop; on-chain records are the moat.

---

## 7. Go-to-market, model and metrics

**Beachhead for the workshop:** Solana hackathon/workshop builders and small launch teams who need credibility; wallet-free preflight users who want a quick second opinion before acting.

**Distribution opportunities:**
- Launchpads / wallets / research communities: embed or link preflight cards and verified project records.
- Founders: verified project profile + evidence pipeline + delivery record.
- Reviewers / attestors: scoped paid review or attestor operations later, with transparent independence.

**Monetization candidates (not finalized):**
- Founder verification/profile or evidence workflow subscriptions.
- B2B preflight / project-record API for wallets, launchpads and aggregators.
- Reviewer/attestor network fees or escrow-free bounties.
- Clearly separated sponsorship (never pay-to-rank or pay-for-verdict).

**Metrics that matter:**
- Wallet-free Explore/preflight sessions; share of users who click out to Jupiter/DexScreener.
- Projects created; evidence uploads per milestone; review turnaround; milestones with 2+ verdicts.
- Tokenomics plans approved; preflight reports run; repeat visits; partner embeds/API calls.

**Moat:**
- On-chain receipt standard: criteria hash → evidence hash → reviewer verdict → indexer → public page.
- Declared-vs-observed methodology + escrow detection + “unknown is not clean” contract.
- Reviewer/attestor history and dispute record; distribution through preflight and launch loop.

---

## 8. Demo showcase dataset

Before a local pitch, seed the showcase dataset:

```bash
cd apps/api
python manage.py seed_demo_showcase
python manage.py seed_demo_declarations
```

This curates four distinct approved records for `/explore`: **Orbit Tools** (rich verified record + real Devnet token launch, uploaded PDF evidence, realistic reviewer comments), **Lumen Pay** (payments), **Tidewater** (DAO treasury) and **Kestrel** (wallet security); hides old E2E artifacts from Explore, and adds a submitted application (Solscribe) for the admin review queue. `seed_demo_declarations` supplies a published team label, a pending liquidity label and a pending tokenomics plan for moderation.

## 9. Generated videos

- **2-minute pitch/demo:** [`docs/videos/trystsol-demo-2min.mp4`](videos/trystsol-demo-2min.mp4): 2:09, H.264/AAC, synthetic voiceover + on-screen captions, real app capture.
- **App usage walkthrough:** [`docs/videos/trystsol-app-usage.mp4`](videos/trystsol-app-usage.mp4): 2:45, full public-user tour: Explore → Orbit project record → Mainnet preflight → Devnet project/tokenomics preflight.

Both videos are silent-safe (burned-in captions); replace the synthetic voiceover with your own recording if desired.

## 10. Demo video plan (summary)

- Full 4-minute shot-by-shot and 60-second cut: see [`docs/DECK_OUTLINE.md`](DECK_OUTLINE.md) and [`docs/DEMO_SCRIPT_2MIN.md`](DEMO_SCRIPT_2MIN.md).
- **Use JUP for the Mainnet preflight demo:** `JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN` (holder concentration works on the configured Helius Mainnet RPC). Avoid showing USDC live; Helius itself hits a provider limit on USDC’s largest accounts and shows `unknown`; if shown, frame unknown as a feature.
- Pre-open tabs: `/explore`, `/projects/orbit-tools-devnet-e2e-10`, `/preflight`, dashboard admin queue, project manage page.
- Re-run `python manage.py seed_demo_declarations` if you consume pending label/plan in rehearsal.
- Keep `/launch` pre-recorded or rehearsed: the Phantom two-signer browser flow has not been manually tested end-to-end; the existing confirmed Devnet launch is the fallback.
- Always overlay: **Devnet registry · Mainnet preflight read-only · Information only, not investment advice.**

---

## 11. What not to say

- Do not call TrystSol a rug checker, safety score, exchange or “buy tokens on TrystSol.” Call it a proof layer with a **Devnet test-mode milestone-gated funding sandbox**. Never imply a live real-money raise or Mainnet funding.
- Do not say “verified safe”; say “reviewed against published criteria” or “observed fact.”
- Do not claim Mainnet launch/trading or production readiness.
- Do not claim the program is audited or that reviewer independence is cryptographically proven.
- Do not present risk heuristics as security guarantees. Unknown is not clean.

---

## 12. Likely Q&A

**Q1. How is this different from RugCheck, Bubblemaps, GMGN, DexScreener?**  
They provide signals, cluster maps or market data. We separate declared, observed and reviewed; attach sources/timestamps/caveats; show delivery history with on-chain reviewer receipts; and link out to them for market action. A clean score is a maybe; we show why.

**Q2. Why no score?**  
Scores are inconsistent across tools, gameable, and can produce false positives (research has documented extreme tools misclassifying mainstream stablecoins). A number hides the caveat; we expose it. A score would need a new decision, methodology, backtesting and legal review (ADR-0018).

**Q3. Who reviews projects, and why trust them?**  
Admin-appointed reviewer wallets, R≥2 published verdicts, mandatory per-round conflict declarations, public reviewer wallet/comment/evidence hash/on-chain tx, disputes. Residual risk: reviewers can collude or make false declarations; the declaration is recorded and published, not cryptographically proven.

**Q4. What stops founders faking evidence?**  
Evidence is hashed; deterministic checks validate GitHub existence/commit timing, Solana transactions/accounts, PDF hash/text and deployment reachability; reviewers judge against immutable criteria. Faking matched evidence is detectable; content quality still needs human review.

**Q5. What stops founders lying about tokenomics?**  
They can declare anything, but the report compares declared buckets to observed balances (`observed_match`, `observed_shortfall`, `observed_excess`, `unknown`, `declared_only`), checks vesting backing, decodes Jupiter Lock escrows, and only shows complete circulating when coverage is 100% and every bucket is observed.

**Q6. Can users buy tokens or fund projects on TrystSol?**  
No token purchases and no real-money funding. On Devnet only, the test-mode sandbox lets supporters pledge valueless test SOL into an on-chain vault whose tranches unlock only after reviewers verify the linked milestone. Mainnet tokens link to Jupiter, DexScreener, Birdeye, Solscan, GeckoTerminal and Solana Explorer; Devnet tokens link only to explorers/preflight.

**Q7. Why not just paste the mint into DexScreener?**  
DexScreener shows markets. TrystSol shows contract facts, holder concentration, metadata mutability, declared vs observed tokenomics and the reviewed build record, and says what is unknown. Then it links to DexScreener/Jupiter if you want to act.

**Q8. Why on-chain? Isn’t a database enough?**  
The program commits criteria hashes, milestone records and reviewer verdicts with wallet signatures. A database proves TrystSol said it; Solana proves which wallet approved which criteria/evidence at what time and survives our server compromise.

**Q9. Is this Mainnet-ready?**  
Registry and launch are Devnet-only. Mainnet preflight is read-only RPC observation. Mainnet launch/trading needs Gate S, audit, multisig, legal review and explicit approval.

**Q10. What about Jupiter Studio / Gate S?**  
Jupiter Studio is Beta, mainnet-oriented, with unconfirmed Devnet support and no third-party commercial terms. We did not pretend it was ready; we proved the provider-neutral adapter with Meteora DBC on Devnet. Gate S stays open.

**Q11. What happens when RPC/API fails?**  
The check becomes `unknown` with the error reason; it never silently passes. We added clear 429 rate-limit messaging and local private Mainnet RPC configuration. Production needs private RPC + monitoring.

**Q12. How do you make money?**  
Not finalized. Candidates: founder verification/evidence workflow, B2B preflight/record API for wallets/launchpads, reviewer/attestor network fees, clearly separated sponsorship. Never selling scores or rankings.

**Q13. What is your moat if a launchpad copies this?**  
Accumulated on-chain records and reviewer/attestor history, declared-vs-observed methodology, regular-user preflight distribution, and integrations. A copied checklist does not copy accumulated receipts.

**Q14. What about AI?**  
Not in the decision path. Deterministic checks first; an advisory summarizer can come later, never verdict. Human review + structured criteria + threshold attestors are the trust path.

**Q15. Can reviewers be automated?**  
Yes, opt-in per milestone (`automation_mode=auto`): structured criteria, threshold automated attestors, separate signer process with local keys; any inconclusive/error falls back to humans. KMS/HSM key custody is future work.

**Q16. Legal position?**  
Information only, not advice; no custody, money transmission, token sale or Mainnet. Publication of named projects/reviewers, launch activity and privacy need jurisdiction-specific legal advice before any public paid pilot.

**Q17. What stops Sybil/fake project spam?**  
Wallet sign-in, admin approval, on-chain registration, authority acceptance, reviewer assignment and evidence hashes create friction and a public trail. Stronger uniqueness/attestation is future work.

**Q18. What is the single next milestone?**  
Get 5–10 real Solana builders through the verified project + preflight loop, measure preflight usage and outbound clicks, and secure launchpad/wallet distribution partners; then Mainnet preflight API + reviewer network operations.

---

## 13. Research sources

- MemeTools: “Rug pulls, bundles, snipers and drainers: how Solana memecoin scams actually work” (Oct 2026): https://memetools.io/news/how-memecoin-scams-work
- Highbar Capital: launchpad comparisons (2026): https://highbar.capital/articles/best-solana-launchpad-2026 and https://highbar.capital/articles/pump-fun-vs-jupiter-studio
- Rug-checker comparisons: https://memescore.io/blog/best-solana-rug-checkers-compared and https://defade.org/blog/best-solana-rug-checkers
- SolRugDetector / false-positive discussion: https://arxiv.org/pdf/2603.24625v1
- Meteora DBC context: https://fullportcapital.co/learn/meteora-dynamic-bonding-curve
- Streamflow token launch checklist (“Publish proof”): https://streamflow.finance/blog/solana-token-launch-checklist
