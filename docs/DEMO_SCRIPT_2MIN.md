# TrystSol — 2-Minute Demo Video Script (with timestamps)

**Target length:** 2:00  
**Format:** 1080p+ screen recording, mic voiceover, captions.  
**Rule:** No wallet needed for the first 90 seconds. Show the product, not slides.

> **Generated version:** [`docs/videos/trystsol-demo-2min.mp4`](videos/trystsol-demo-2min.mp4) (2:06, synthetic voiceover + burned-in captions).  
> **Full app walkthrough:** [`docs/videos/trystsol-app-usage.mp4`](videos/trystsol-app-usage.mp4) (2:40).

---

## Before you hit record

- Open tabs in this order:
  1. `http://localhost:3000/explore`
  2. `http://localhost:3000/projects/orbit-tools-devnet-e2e-10`
  3. `http://localhost:3000/preflight`
  4. `http://localhost:3000/dashboard` (optional admin queue)
- Confirm the stack is healthy: `docker compose ps` and `/api/health/`.
- If you consumed pending demo items during rehearsal, re-seed:
  ```bash
  cd apps/api && python manage.py seed_demo_declarations
  ```
- Use **JUP for the Mainnet preflight demo**: `JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN` (holder concentration loads). Do **not** use USDC live — Helius returns a provider limit on USDC largest accounts (`unknown`).
- Keep the Devnet project URL ready:
  `/preflight?chain=devnet&project=orbit-tools-devnet-e2e-10&mint=2yjDm4dS2himRwi4Xg1TrJu2t8MpUkjy45UYo1PrvCzM`
- Overlay throughout: **Devnet registry · Mainnet preflight read-only · Info only, not investment advice.**

---

## Timestamped script

| Time | Screen / action | Voiceover |
|---|---|---|
| **0:00–0:12** | `http://localhost:3000/` or `/explore` hero. Slow scroll to project cards. | “Solana lets anyone launch a token in five minutes. One 2025 study flagged roughly three in four new Solana tokens as rugs. But the deeper problem is trust: who is actually building, what did they promise — and does reality match?” |
| **0:12–0:24** | Cut to `/explore`. No wallet connected. Point out “No wallet or sign-in needed” copy; type “Orbit” in search. | “TrystSol starts with the regular user. No wallet, no sign-up. Explore public project records — what was declared, what was observed, and what independent reviewers verified.” |
| **0:24–0:40** | Click **Orbit Tools** → `/projects/orbit-tools-devnet-e2e-10`. Show header badges (Approved, Registered on Devnet), delivery progress, Devnet token card. | “Here’s a real Devnet project: approved, registered on Solana, with a confirmed Devnet token launch. Progress only counts milestones that were actually verified — no self-reported score.” |
| **0:40–1:05** | Scroll to **Reviewed claims**: criteria version/hash, evidence filename, reviewer wallets, conflict declarations, on-chain transaction links. Briefly show automated Proof Engine checks and Project Pulse. | “Every claim shows its criteria hash, evidence hash, reviewer wallet, conflict declaration and on-chain transaction. Automated checks — GitHub, Solana, documents, deployments — sit beside human review as advisory facts, never a verdict.” |
| **1:05–1:20** | Click **Pre-flight** or use tab → `/preflight`. Click **Mainnet**, paste `JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN`. Click **Run pre-flight**. | “Now the ten-second check. Paste a Mainnet mint — one box, no wallet. TrystSol returns sourced facts, not raw JSON.” |
| **1:20–1:45** | Show top summary cards + “At a glance”; scroll through contract checks. Pause on “In short” lines, attention badges, data table. | “At a glance: five clean observations, three needing attention, two unknown. Every check has a plain-English ‘In short’ analysis and a table. Unknown is never folded into clean. ‘Attention’ is a review convention, not a verdict — and there is no score.” |
| **1:45–1:58** | Scroll to **Inspect or trade elsewhere**: Jupiter, DexScreener, Birdeye, Solscan, GeckoTerminal, Solana Explorer. | “When you’re ready to inspect further or trade, we link out to Jupiter, DexScreener, Birdeye, Solscan, GeckoTerminal and Solana Explorer. TrystSol never executes trades or custodies tokens.” |
| **1:58–2:10** | Navigate to Devnet preflight URL with project + mint (`/preflight?chain=devnet&project=orbit-tools-devnet-e2e-10&mint=2yjD…`). Scroll to **Declared tokenomics** and wallet labels. | “Link the same mint to its project and preflight joins the approved labels and tokenomics plan — comparing each declared bucket with the observed balance. Declared, observed and reviewed finally live in one place.” |
| **2:10–2:20** | End card: **Proof, not promises.** + `/explore` · `/preflight` + disclaimer. | “No score. No custody. No advice. Facts with sources, and receipts on Solana. TrystSol — proof, not promises.” |

*(If you need the video under 2:00, trim the Orbit scroll at 0:24–0:40 and the tokenomics stop at 1:58–2:10. Keep the Mainnet table demo and external links — that’s the aha moment.)*

---

## Optional 60-second cut

| Time | Voiceover / screen |
|---|---|
| 0:00–0:08 | “$5 to launch a token. ~3 in 4 new Solana tokens flagged as rugs in one 2025 study. Scores don’t fix that.” |
| 0:08–0:18 | “TrystSol separates declared, observed and reviewed — and writes receipts to Solana.” Show project record. |
| 0:18–0:35 | Mainnet preflight JUP: tables, “At a glance”, “In short”, attention/unknown. |
| 0:35–0:48 | Scroll external links: Jupiter, DexScreener, others. “Inspect further or trade elsewhere — we don’t execute or custody.” |
| 0:48–0:56 | Devnet tokenomics: declared vs observed. |
| 0:56–1:00 | “Proof, not promises. No score. No custody. No advice.” |

---

## Recording checklist

- [ ] Do a dry run once with the exact mint and URLs.
- [ ] Hard refresh browser; ensure latest web container is running.
- [ ] Blur or hide any `.env`, terminal secrets, or Phantom private-key screens.
- [ ] Keep cursor movements slow; zoom UI ~125% if screen recording is 1080p.
- [ ] Have a pre-recorded fallback if network/RPC is slow; mainnet reads can take several seconds.
- [ ] Mention “Devnet registry; Mainnet preflight is read-only” early or as overlay.
- [ ] Do not claim safety, trading execution, custody, audited program, or Mainnet launch.
