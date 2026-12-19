import {
  buildPool,
  capabilities,
  poolStatus,
  sendSignedTransaction,
  type BuildPoolInput,
  type SendInput,
  type StatusInput,
} from "./dbc.js";

async function readStdin(): Promise<string> {
  const chunks: Buffer[] = [];
  for await (const chunk of process.stdin) {
    chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk));
  }
  return Buffer.concat(chunks).toString("utf8").trim();
}

function parsePayload(raw: string): Record<string, unknown> {
  if (!raw) return {};
  try {
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      throw new Error("payload must be a JSON object");
    }
    return parsed as Record<string, unknown>;
  } catch (error) {
    throw new Error(`invalid JSON payload: ${(error as Error).message}`);
  }
}

function requireString(payload: Record<string, unknown>, key: string): string {
  const value = payload[key];
  if (typeof value !== "string" || !value.trim()) {
    throw new Error(`${key} is required`);
  }
  return value.trim();
}

async function main(): Promise<void> {
  const command = process.argv[2];
  const payload = parsePayload(await readStdin());

  switch (command) {
    case "capabilities":
      console.log(JSON.stringify(capabilities()));
      return;
    case "build-pool": {
      const input: BuildPoolInput = {
        rpcUrl: requireString(payload, "rpcUrl"),
        config: requireString(payload, "config"),
        baseMint: requireString(payload, "baseMint"),
        payer: requireString(payload, "payer"),
        poolCreator:
          typeof payload.poolCreator === "string" ? payload.poolCreator : undefined,
        name: requireString(payload, "name"),
        symbol: requireString(payload, "symbol"),
        uri: requireString(payload, "uri"),
        recentBlockhash:
          typeof payload.recentBlockhash === "string"
            ? payload.recentBlockhash
            : undefined,
      };
      console.log(JSON.stringify(await buildPool(input)));
      return;
    }
    case "send": {
      const input: SendInput = {
        rpcUrl: requireString(payload, "rpcUrl"),
        signedTransaction: requireString(payload, "signedTransaction"),
        blockhash:
          typeof payload.blockhash === "string" ? payload.blockhash : undefined,
        lastValidBlockHeight:
          typeof payload.lastValidBlockHeight === "number"
            ? payload.lastValidBlockHeight
            : undefined,
      };
      console.log(JSON.stringify(await sendSignedTransaction(input)));
      return;
    }
    case "status": {
      const input: StatusInput = {
        rpcUrl: requireString(payload, "rpcUrl"),
        pool: typeof payload.pool === "string" ? payload.pool : undefined,
        baseMint:
          typeof payload.baseMint === "string" ? payload.baseMint : undefined,
      };
      console.log(JSON.stringify(await poolStatus(input)));
      return;
    }
    default:
      throw new Error(
        "usage: cli.js <capabilities|build-pool|send|status> < payload.json"
      );
  }
}

main().catch((error) => {
  console.error(JSON.stringify({ error: (error as Error).message }));
  process.exit(1);
});
