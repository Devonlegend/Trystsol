import {
  Connection,
  PublicKey,
  Transaction,
} from "@solana/web3.js";
import {
  DynamicBondingCurveClient,
  deriveDbcPoolAddress,
} from "@meteora-ag/dynamic-bonding-curve-sdk";

export const DBC_PROGRAM_ID = "dbcij3LWUppWqq96dh6gJWwBifmcGfLSB5D4DuSMaqN";

export type BuildPoolInput = {
  rpcUrl: string;
  config: string;
  baseMint: string;
  payer: string;
  poolCreator?: string;
  name: string;
  symbol: string;
  uri: string;
  recentBlockhash?: string;
};

export type BuildPoolResult = {
  provider: "meteora_dbc";
  programId: string;
  cluster: string;
  config: string;
  baseMint: string;
  pool: string;
  transaction: string;
  blockhash: string;
  lastValidBlockHeight: number | null;
  requiredSigners: string[];
  quoteMint: string;
  tokenDecimal: number;
  preMigrationTokenSupply: string;
  postMigrationTokenSupply: string;
};

export type SendInput = {
  rpcUrl: string;
  signedTransaction: string;
  blockhash?: string;
  lastValidBlockHeight?: number;
};

export type StatusInput = {
  rpcUrl: string;
  pool?: string;
  baseMint?: string;
};

function connectionFor(rpcUrl: string): Connection {
  if (!rpcUrl) {
    throw new Error("rpcUrl is required");
  }
  return new Connection(rpcUrl, "confirmed");
}

function encodeUnsigned(transaction: Transaction): string {
  return transaction
    .serialize({ requireAllSignatures: false, verifySignatures: false })
    .toString("base64");
}

export async function buildPool(input: BuildPoolInput): Promise<BuildPoolResult> {
  if (!input.config) throw new Error("config is required");
  if (!input.baseMint) throw new Error("baseMint is required");
  if (!input.payer) throw new Error("payer is required");
  if (!input.name) throw new Error("name is required");
  if (!input.symbol) throw new Error("symbol is required");
  if (!input.uri) throw new Error("uri is required");

  const connection = connectionFor(input.rpcUrl);
  const client = new DynamicBondingCurveClient(connection, "confirmed");

  const config = new PublicKey(input.config);
  const baseMint = new PublicKey(input.baseMint);
  const payer = new PublicKey(input.payer);
  const poolCreator = input.poolCreator ? new PublicKey(input.poolCreator) : payer;

  const configState = await client.state.getPoolConfig(config);
  if (!configState) {
    throw new Error(`DBC pool config not found on this cluster: ${config.toBase58()}`);
  }

  const pool = deriveDbcPoolAddress(configState.quoteMint, baseMint, config);
  const transaction = await client.creator.createPool({
    name: input.name,
    symbol: input.symbol,
    uri: input.uri,
    payer,
    poolCreator,
    config,
    baseMint,
  });

  const latest = input.recentBlockhash
    ? { blockhash: input.recentBlockhash, lastValidBlockHeight: null }
    : await connection.getLatestBlockhash("confirmed");

  transaction.feePayer = payer;
  transaction.recentBlockhash = latest.blockhash;

  return {
    provider: "meteora_dbc",
    programId: DBC_PROGRAM_ID,
    cluster: input.rpcUrl.includes("devnet") ? "devnet" : "unknown",
    config: config.toBase58(),
    baseMint: baseMint.toBase58(),
    pool: pool.toBase58(),
    transaction: encodeUnsigned(transaction),
    blockhash: latest.blockhash,
    lastValidBlockHeight: latest.lastValidBlockHeight ?? null,
    requiredSigners: [payer.toBase58(), baseMint.toBase58()],
    quoteMint: configState.quoteMint.toBase58(),
    tokenDecimal: Number(configState.tokenDecimal),
    preMigrationTokenSupply: configState.preMigrationTokenSupply.toString(),
    postMigrationTokenSupply: configState.postMigrationTokenSupply.toString(),
  };
}

export async function sendSignedTransaction(input: SendInput): Promise<{
  signature: string;
  slot: number | null;
}> {
  const connection = connectionFor(input.rpcUrl);
  const raw = Buffer.from(input.signedTransaction, "base64");
  const signature = await connection.sendRawTransaction(raw, {
    skipPreflight: false,
    preflightCommitment: "confirmed",
  });

  if (input.blockhash && input.lastValidBlockHeight) {
    await connection.confirmTransaction(
      {
        signature,
        blockhash: input.blockhash,
        lastValidBlockHeight: input.lastValidBlockHeight,
      },
      "confirmed"
    );
  } else {
    await connection.confirmTransaction(signature, "confirmed");
  }

  return { signature, slot: await connection.getSlot("confirmed") };
}

export async function poolStatus(input: StatusInput): Promise<Record<string, unknown>> {
  const connection = connectionFor(input.rpcUrl);
  const client = new DynamicBondingCurveClient(connection, "confirmed");

  let pool = input.pool ? new PublicKey(input.pool) : null;
  if (!pool && input.baseMint) {
    const found = await client.state.getPoolByBaseMint(input.baseMint);
    pool = found?.publicKey ?? null;
  }
  if (!pool) {
    return { found: false };
  }

  const state = await client.state.getPool(pool);
  if (!state) {
    return { found: false, pool: pool.toBase58() };
  }
  const config = await client.state.getPoolConfig(state.poolState.config);

  return {
    found: true,
    pool: pool.toBase58(),
    baseMint: state.poolState.baseMint.toBase58(),
    config: state.poolState.config.toBase58(),
    creator: state.poolState.creator.toBase58(),
    quoteMint: config?.quoteMint.toBase58() ?? null,
    quoteReserve: state.poolState.quoteReserve.toString(),
    migrationQuoteThreshold: config?.migrationQuoteThreshold.toString() ?? null,
    sqrtPrice: state.poolState.sqrtPrice.toString(),
  };
}

export function capabilities(): Record<string, unknown> {
  return {
    provider: "meteora_dbc",
    programId: DBC_PROGRAM_ID,
    clusters: ["devnet", "mainnet-beta"],
    flow: ["build-pool", "client-signs", "send"],
    note: "Devnet uses the same program ID; the automatic migration keeper is mainnet-only.",
  };
}
