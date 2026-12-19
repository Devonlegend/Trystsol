import assert from "node:assert/strict";
import test from "node:test";

import {
  buildPool,
  capabilities,
  poolStatus,
  sendSignedTransaction,
} from "../src/dbc.js";

test("capabilities declares the Devnet Meteora DBC provider", () => {
  const caps = capabilities();
  assert.equal(caps.provider, "meteora_dbc");
  assert.equal(caps.programId, "dbcij3LWUppWqq96dh6gJWwBifmcGfLSB5D4DuSMaqN");
  assert.deepEqual(caps.clusters, ["devnet", "mainnet-beta"]);
  assert.ok(Array.isArray(caps.flow));
  assert.match(String(caps.note), /mainnet-only/i);
});

test("buildPool requires every essential input before opening a connection", async () => {
  const base = {
    rpcUrl: "http://127.0.0.1:1",
    config: "config",
    baseMint: "mint",
    payer: "payer",
    name: "Orbit",
    symbol: "ORBIT",
    uri: "https://example.test/orbit.json",
  };
  for (const key of ["config", "baseMint", "payer", "name", "symbol", "uri"] as const) {
    const input = { ...base, [key]: "" };
    await assert.rejects(() => buildPool(input), new RegExp(`${key} is required`));
  }
});

test("sendSignedTransaction rejects an empty RPC URL", async () => {
  await assert.rejects(
    () => sendSignedTransaction({ rpcUrl: "", signedTransaction: "AQ==" }),
    /rpcUrl is required/,
  );
});

test("poolStatus rejects an empty RPC URL", async () => {
  await assert.rejects(() => poolStatus({ rpcUrl: "" }), /rpcUrl is required/);
});

test("invalid base58 addresses fail before any network call", async () => {
  await assert.rejects(
    () =>
      buildPool({
        rpcUrl: "http://127.0.0.1:1",
        config: "not-a-valid-address",
        baseMint: "not-a-valid-address",
        payer: "not-a-valid-address",
        name: "Orbit",
        symbol: "ORBIT",
        uri: "https://example.test/orbit.json",
      }),
    /Invalid public key input|Non-base58/i,
  );
});
