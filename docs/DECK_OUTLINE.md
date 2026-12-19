# TrystSol — Slide-by-Slide Deck Outline

**Suggested length:** 10–12 slides, 5-minute talk + demo.  
**Tone:** Concrete, receipts-first, anti-hype. Never claim safety, trading, custody or Mainnet launch.

---

## Slide 1 — Title
**On slide:**  
# Proof, not promises.  
### TrystSol — the proof layer for Solana launches  
Devnet pilot · facts, declared vs observed, reviewer receipts  
*Information only — not investment advice*

**Speaker line:** “Solana made launching a token cheap. We make the claims behind it checkable.”  
**Visual:** Clean hero / product mockup (project page or preflight table) with the line “Declared · Observed · Reviewed.”

---

## Slide 2 — The problem is not just bad code
**On slide:**
- **~76,000 of 100,000** new Solana tokens flagged as rugs in one H1 2025 study
- **$151M+** taken from buyers in that sample
- **98.6%** of 7M+ Pump.fun launches flagged pump-and-dumps by one report’s definition *(definitions vary; the pattern is consistent)*
- Launching costs $5 and 5 minutes; **trust is the missing layer**

**Speaker line:** “The market has no shortage of launches. It has a shortage of evidence.”  
**Source footnote:** MemeTools field guide (Oct 2026), citing H1 2025 study; Solidus Labs via MemeTools.

---

## Slide 3 — Why existing tools leave a gap
**On slide (comparison columns):**
- **Risk scores** (RugCheck / SolSniffer / DeFade): inconsistent scales, false positives, “clean is a maybe”
- **Holder maps** (Bubblemaps / GMGN): clusters and leads, not a delivery record
- **Markets** (DexScreener / Birdeye): price/liquidity, not whether the team ships
- **Launchpads** (Pump.fun / Jupiter Studio): launch volume, not independent proof

**Callout:** “A clean score is a maybe.” — MemeTools field guide  
**Speaker line:** “Everyone is inspecting the token for five minutes. Nobody is keeping a verifiable record of what the team actually delivered.”

---

## Slide 4 — The insight: separate three things
**On slide (three columns):**
1. **Declared** — what the founder says: tokenomics, buckets, wallets, labels, vesting
2. **Observed** — what chain and public sources show: authorities, extensions, metadata, holders, balances, GitHub, deployments
3. **Reviewed** — independent reviewers verify evidence against immutable criteria, with wallet, conflict declaration, hash, timestamp and on-chain transcript

**Footer:** No composite score. No “safe” badge. Every claim has a source, time and caveat.  
**Speaker line:** “Stop asking for one more number. Show us what was promised, what was observed, and who checked it.”

---

## Slide 5 — The product
**On slide:** **TrystSol = regular-user preflight + public project records + on-chain receipts**

Three surfaces:
- `/explore` — browse approved project records, no wallet required
- `/preflight` — paste a Devnet or Mainnet mint/wallet; sourced checks, tables + plain-language “In short” analysis; links out to Jupiter / DexScreener / Birdeye / Solscan / GeckoTerminal / Explorer
- `/projects/<slug>` — reviewed milestones, evidence, Proof Engine report, reviewer verdicts, Project Pulse, treasury, labels, tokenomics

**Speaker line:** “The front door is a ten-second fact check; the retention layer is the full proof record.”

---

## Slide 6 — Demo (screen share)
**On slide:** Keep minimal — live demo cue.
- Explore no-wallet → Orbit project → Mainnet preflight (JUP) → Devnet tokenomics link
- Show: “At a glance”, “In short”, tables, attention/unknown, external links

**Speaker line:** “Watch how one mint connects preflight facts to a project record to where a user can inspect or trade.”

---

## Slide 7 — How it all links from preflight
**On slide (flow diagram):**
```
Mint / wallet
   ↓
/preflight (Devnet | Mainnet)
   ├─ contract & authorities
   ├─ holder concentration / wallet history / funding
   ├─ declared labels + tokenomics (if project linked)
   └─ external: Jupiter · DexScreener · Solscan · explorers
        ↓
/projects/<slug> — evidence · Proof Engine · reviewer verdicts · on-chain tx
        ↕
Founder flow: criteria hash → milestone → evidence → 2+ reviewers → indexer
        ↕
/launch (Devnet pilot) → mint linked → prefill preflight + tokenomics
```
**Footer:** Unknown is not clean. No score. No custody. No trading.

---

## Slide 8 — It is already real (proof, not slides)
**On slide:**
- Anchor program on Devnet: `CThoKseeGQf6wN4jVADhLm549Nw89rsNL8p684iTK8BB` — 17 instructions, 19 tests
- **262 backend tests**, 5 launch-bridge tests, production web build green
- Real Devnet launch through Meteora DBC:
  - mint `2yjDm4dS…CzM`, pool `J9ST…c22a`, config `12kE9…jQ9H`
- Evidence uploads, Proof Engine, Pulse, tokenomics verification, Mainnet read-only preflight
- Stack: Anchor · Django/Celery/Postgres/Redis · Node indexer · Next.js · Node launch bridge

**Speaker line:** “This is not a mockup. The chain interactions, reviewer verdicts, evidence pipeline and preflight are working today on Devnet.”

---

## Slide 9 — Business model and go-to-market
**On slide:**
- **Beachhead:** Solana hackathon/workshop builders and early launch teams
- **Distribution:** wallets, launchpads, research communities, preflight embeds
- **Model candidates:** founder verification workflow · B2B preflight/record API · reviewer/attestor network fees · separated sponsorship
- **Non-negotiable:** never sell scores, rankings or verdicts

**Speaker line:** “We monetize verification infrastructure and distribution, not investor confusion.”

---

## Slide 10 — Boundaries and roadmap
**On slide:**
- **Live:** Devnet registry + launch pilot; Mainnet preflight read-only; external market links
- **Next:** partner distributions, reviewer network operations, API, more chains/integrations, evidence depth
- **Blocked/out of scope until approved:** Jupiter Studio/Swap (Gate S), Mainnet launch/trading, custody, audit/multisig, AI in decision path

**Speaker line:** “We deliberately do not hold funds, execute trades or sell a score. That is what lets us be a neutral proof layer.”

---

## Slide 11 — Moat
**On slide:**
- On-chain receipt standard: criteria hash → evidence hash → reviewer verdict → indexer → public page
- Declared-vs-observed methodology + escrow detection + “unknown is not clean”
- Reviewer/attestor history, conflict declarations and disputes
- Preflight front door + launch-to-proof loop + partner integration hooks

**Speaker line:** “A checklist can be copied. Years of receipts and reviewer history cannot.”

---

## Slide 12 — Ask / close
**On slide:**
# Proof, not promises.
**Try it:** `/explore` · `/preflight` · `/projects/orbit-tools-devnet-e2e-10`  
**We are looking for:** design partners (founders/launchpads/wallets), reviewers/attestors, pilot users  
**Info only. Not investment advice. No custody. No trading.**

**Speaker line:** “Paste a token or wallet into TrystSol before you act — and if you build on Solana, let your work be checkable.”

---

## Speaker timing (5 min)
| Time | Slide |
|---|---|
| 0:00–0:30 | 1 Title + hook |
| 0:30–1:15 | 2–3 Problem + why existing tools leave a gap |
| 1:15–2:00 | 4–5 Insight + product |
| 2:00–3:30 | 6–7 Demo + how preflight links up |
| 3:30–4:15 | 8 Proof it’s real + 9 model/GTM |
| 4:15–4:45 | 10–11 Boundaries + moat |
| 4:45–5:00 | 12 Ask/close |
