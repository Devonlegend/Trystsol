#!/usr/bin/env bash
# Create a Devnet Token-2022 mint and run the launch pre-flight against it.
#
# Usage:
#   ./scripts/preflight-demo.sh            # mint with attention-heavy extensions
#   ./scripts/preflight-demo.sh clean      # plain mint, no extensions
#
# Requires the Solana CLI, spl-token 5.x and Devnet SOL. The API must be running
# (default http://127.0.0.1:8000). Set API_URL / RPC_URL to override.

set -euo pipefail

MODE="${1:-hostile}"
API_URL="${API_URL:-http://127.0.0.1:8000}"
RPC_URL="${RPC_URL:-https://api.devnet.solana.com}"
TOKEN_2022_PROGRAM_ID="TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
OUT="${OUT:-/tmp/trystsol-preflight-demo.json}"

if [[ "$MODE" != "hostile" && "$MODE" != "clean" ]]; then
  echo "Usage: $0 [hostile|clean]" >&2
  exit 2
fi

for command in solana spl-token curl python3; do
  if ! command -v "$command" >/dev/null 2>&1; then
    echo "Missing required command: $command" >&2
    exit 1
  fi
done

balance="$(solana balance --url "$RPC_URL" | awk '{print $1}')"
if awk "BEGIN {exit !($balance < 0.05)}"; then
  echo "Balance is ${balance} SOL; requesting a Devnet airdrop…"
  if ! solana airdrop 1 --url "$RPC_URL"; then
    echo "Airdrop failed. Fund the CLI wallet and retry." >&2
    exit 1
  fi
fi

extensions=(--program-id "$TOKEN_2022_PROGRAM_ID")
if [[ "$MODE" == "hostile" ]]; then
  extensions+=(
    --enable-permanent-delegate
    --enable-transfer-hook
    --enable-pause
    --enable-close
    --enable-freeze
  )
fi

echo "Creating a Token-2022 mint (${MODE})…"
create_output="$(spl-token create-token "${extensions[@]}" --url "$RPC_URL")"
echo "$create_output"
mint="$(printf '%s\n' "$create_output" \
  | sed -n 's/^Creating token[[:space:]]\{1,\}\([1-9A-HJ-NP-Za-km-z]\{32,44\}\).*/\1/p' \
  | head -n 1)"
if [[ -z "$mint" ]]; then
  echo "Could not read the mint address from spl-token output." >&2
  exit 1
fi

echo "Creating a token account and minting 1,000,000 units…"
spl-token create-account "$mint" --program-id "$TOKEN_2022_PROGRAM_ID" --url "$RPC_URL" >/dev/null
spl-token mint "$mint" 1000000 --url "$RPC_URL" >/dev/null

wallet="$(solana address)"
echo
echo "Mint:   $mint"
echo "Wallet: $wallet"
echo "Explorer: https://explorer.solana.com/address/$mint?cluster=devnet"
echo
echo "Running pre-flight…"
curl -fsS "$API_URL/api/preflight/?mint=$mint&wallet=$wallet" -o "$OUT"

python3 - "$OUT" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    report = json.load(handle)

total = sum(len(section["checks"]) for section in report["sections"])
print(f"chain={report['chain']} checks={total} labels={len(report['declared_labels'])}")
for section in report["sections"]:
    print(f"\n{section['title']}")
    for item in section["checks"]:
        print(f"  {item['status']:<18} {item['label']}")
print("\nFull report:", sys.argv[1])
print("Note: this is a facts-only report. There is no score or verdict.")
PY
