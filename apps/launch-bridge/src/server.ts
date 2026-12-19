import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import {
  buildPool,
  capabilities,
  poolStatus,
  sendSignedTransaction,
  type BuildPoolInput,
  type SendInput,
  type StatusInput,
} from "./dbc.js";

const PORT = Number(process.env.PORT ?? 8790);
const MAX_BODY_BYTES = 2 * 1024 * 1024;

async function readJson(req: IncomingMessage): Promise<Record<string, unknown>> {
  const chunks: Buffer[] = [];
  let total = 0;
  for await (const chunk of req) {
    const buffer = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
    total += buffer.length;
    if (total > MAX_BODY_BYTES) {
      throw new Error("request body is too large");
    }
    chunks.push(buffer);
  }
  const raw = Buffer.concat(chunks).toString("utf8").trim();
  if (!raw) return {};
  const parsed = JSON.parse(raw);
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    throw new Error("request body must be a JSON object");
  }
  return parsed as Record<string, unknown>;
}

function requireString(payload: Record<string, unknown>, key: string): string {
  const value = payload[key];
  if (typeof value !== "string" || !value.trim()) {
    throw new Error(`${key} is required`);
  }
  return value.trim();
}

function sendJson(res: ServerResponse, status: number, body: unknown): void {
  const payload = JSON.stringify(body);
  res.writeHead(status, {
    "content-type": "application/json",
    "content-length": Buffer.byteLength(payload),
  });
  res.end(payload);
}

async function handle(req: IncomingMessage, res: ServerResponse): Promise<void> {
  if (req.method !== "POST") {
    sendJson(res, 405, { error: "method not allowed" });
    return;
  }
  const path = new URL(req.url ?? "/", "http://bridge.local").pathname;
  const payload = await readJson(req);

  switch (path) {
    case "/capabilities":
      sendJson(res, 200, capabilities());
      return;
    case "/build-pool": {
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
      sendJson(res, 200, await buildPool(input));
      return;
    }
    case "/send": {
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
      sendJson(res, 200, await sendSignedTransaction(input));
      return;
    }
    case "/status": {
      const input: StatusInput = {
        rpcUrl: requireString(payload, "rpcUrl"),
        pool: typeof payload.pool === "string" ? payload.pool : undefined,
        baseMint:
          typeof payload.baseMint === "string" ? payload.baseMint : undefined,
      };
      sendJson(res, 200, await poolStatus(input));
      return;
    }
    default:
      sendJson(res, 404, { error: "unknown route" });
  }
}

createServer((req, res) => {
  handle(req, res).catch((error) => {
    sendJson(res, 400, { error: (error as Error).message });
  });
}).listen(PORT, () => {
  console.log(`launch-bridge listening on :${PORT}`);
});
