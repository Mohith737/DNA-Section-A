import { request as playwrightRequest } from "@playwright/test";
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

type AdminKey = {
  kid: string;
  privateKey: string;
};

type CreatedUser = {
  id: number;
  email: string;
  full_name: string;
  role: string;
};

const THIS_DIR = path.dirname(fileURLToPath(import.meta.url));
const AUTH_DIR = path.resolve(THIS_DIR, "..", ".auth");
const STORAGE_STATE_PATH = path.resolve(AUTH_DIR, "storage-state.json");
const MANAGER_STATE_PATH = path.resolve(AUTH_DIR, "manager-state.json");
const HR_STATE_PATH = path.resolve(AUTH_DIR, "hr-state.json");
const ADMIN_STATE_PATH = path.resolve(AUTH_DIR, "admin-state.json");
const DEFAULT_API_BASE_URL = "http://localhost:8000";
const DEFAULT_TEST_USER_DOMAIN = "dna.example.com";

function base64UrlEncode(input: Buffer | string): string {
  const buffer = typeof input === "string" ? Buffer.from(input) : input;
  return buffer
    .toString("base64")
    .replace(/=/g, "")
    .replace(/\+/g, "-")
    .replace(/\//g, "_");
}

function normalizePrivateKey(raw: string): string {
  const value = raw.trim().replace(/\\n/g, "\n");
  if (value.includes("BEGIN PRIVATE KEY")) {
    return value;
  }
  try {
    const decoded = Buffer.from(value, "base64").toString("utf8");
    if (decoded.includes("BEGIN PRIVATE KEY")) {
      return decoded;
    }
  } catch {
    // Ignore base64 decode failures; fall back to the raw value.
  }
  return value;
}

function loadAdminKeyFromCli(): AdminKey | null {
  const dnaDir = path.join(os.homedir(), ".dna");
  const activeKeyPath = path.join(dnaDir, "admin_jwt_active.json");
  if (!fs.existsSync(activeKeyPath)) {
    return null;
  }
  const raw = fs.readFileSync(activeKeyPath, "utf8");
  const data = JSON.parse(raw) as { kid?: string; private_key_path?: string };
  if (!data.kid || !data.private_key_path) {
    throw new Error("Invalid ~/.dna/admin_jwt_active.json (missing kid or private_key_path).");
  }
  if (!fs.existsSync(data.private_key_path)) {
    throw new Error(`Admin private key missing at ${data.private_key_path}.`);
  }
  const privateKey = fs.readFileSync(data.private_key_path, "utf8");
  return { kid: data.kid, privateKey };
}

function loadAdminKeyFromEnv(): AdminKey | null {
  const envPrivateKey = process.env.ADMIN_JWT_PRIVATE_KEY;
  if (!envPrivateKey) {
    return null;
  }
  const kid = process.env.ADMIN_JWT_KID;
  if (!kid) {
    throw new Error("ADMIN_JWT_KID is required when using ADMIN_JWT_PRIVATE_KEY.");
  }
  return { kid, privateKey: normalizePrivateKey(envPrivateKey) };
}

function loadAdminKey(): AdminKey {
  const cliKey = loadAdminKeyFromCli();
  if (cliKey) {
    return cliKey;
  }
  const envKey = loadAdminKeyFromEnv();
  if (envKey) {
    return envKey;
  }
  throw new Error(
    "No admin private key found. Create a CLI key pair (dna auth create-key-pair) " +
      "or set ADMIN_JWT_PRIVATE_KEY + ADMIN_JWT_KID.",
  );
}

function makeAdminJwt(privateKey: string, kid: string): string {
  const now = Math.floor(Date.now() / 1000);
  const header = { alg: "RS256", typ: "JWT", kid };
  const payload = { sub: "dna-playwright", iat: now, exp: now + 300 };
  const encodedHeader = base64UrlEncode(JSON.stringify(header));
  const encodedPayload = base64UrlEncode(JSON.stringify(payload));
  const signingInput = `${encodedHeader}.${encodedPayload}`;
  const signature = crypto.createSign("RSA-SHA256").update(signingInput).sign(privateKey);
  return `${signingInput}.${base64UrlEncode(signature)}`;
}

async function callJson<T>(
  baseURL: string,
  token: string,
  pathName: string,
  payload: Record<string, unknown>,
): Promise<T> {
  const api = await playwrightRequest.newContext({ baseURL });
  const response = await api.post(pathName, {
    data: payload,
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok()) {
    const body = await response.text();
    await api.dispose();
    if (response.status() === 404) {
      throw new Error(
        "Playwright setup failed: impersonation is disabled. " +
          "Enable it by setting ALLOW_IMPERSONATE=true and configuring ADMIN_JWT_PUBLIC_KEYS. " +
          "See docs/impersonation.md.",
      );
    }
    throw new Error(`Admin request failed (${response.status()}): ${body}`);
  }
  const data = (await response.json()) as T;
  await api.dispose();
  return data;
}

async function ensureApiReachable(baseURL: string): Promise<void> {
  const api = await playwrightRequest.newContext({ baseURL });
  try {
    const response = await api.get("/health");
    if (!response.ok()) {
      throw new Error(
        `Playwright setup failed: backend health check returned ${response.status()} at ${baseURL}/health. ` +
          "Start backend on the expected URL/port before running E2E.",
      );
    }
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    throw new Error(
      `Playwright setup failed: cannot reach backend at ${baseURL}. ` +
        "Start backend (FastAPI) on that URL/port, then rerun E2E. " +
        `Original error: ${message}`,
    );
  } finally {
    await api.dispose();
  }
}

async function impersonateAndSaveState(
  baseURL: string,
  token: string,
  email: string,
  fullName: string,
  storagePath: string,
  seedHolidays = false,
): Promise<void> {
  const api = await playwrightRequest.newContext({ baseURL });
  const response = await api.post("/api/admin/impersonate", {
    data: { email, full_name: fullName },
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok()) {
    const body = await response.text();
    await api.dispose();
    if (response.status() === 404) {
      throw new Error(
        "Playwright setup failed: impersonation is disabled. " +
          "Enable it by setting ALLOW_IMPERSONATE=true and configuring ADMIN_JWT_PUBLIC_KEYS. " +
          "See docs/impersonation.md.",
      );
    }
    throw new Error(`Impersonate failed (${response.status()}): ${body}`);
  }
  const { csrf } = (await response.json()) as { csrf: string };

  if (seedHolidays) {
    const holidaysResponse = await api.get("/api/v1/holidays");
    if (!holidaysResponse.ok()) {
      const body = await holidaysResponse.text();
      await api.dispose();
      throw new Error(`Fetch holidays failed (${holidaysResponse.status()}): ${body}`);
    }
    const holidays = (await holidaysResponse.json()) as Array<{ id: number }>;
    if (holidays.length === 0) {
      const year = new Date().getFullYear();
      const createResponse = await api.post("/api/v1/holidays", {
        data: {
          name: "New Year's Day",
          date: `${year}-01-01`,
        },
        headers: { "X-CSRF-Token": csrf },
      });
      if (!createResponse.ok()) {
        const body = await createResponse.text();
        await api.dispose();
        throw new Error(`Create holiday failed (${createResponse.status()}): ${body}`);
      }
    }
  }

  fs.mkdirSync(path.dirname(storagePath), { recursive: true });
  await api.storageState({ path: storagePath });
  await api.dispose();
}

async function fetchUsersWithAdminSession(
  baseURL: string,
  storageState: string,
): Promise<CreatedUser[]> {
  const api = await playwrightRequest.newContext({ baseURL, storageState });
  const sessionInfo = await api.get("/auth/session");
  if (!sessionInfo.ok()) {
    const body = await sessionInfo.text();
    await api.dispose();
    throw new Error(`Failed to fetch session: ${body}`);
  }
  const { csrf } = (await sessionInfo.json()) as { csrf: string };
  const response = await api.get("/api/v1/users", { headers: { "X-CSRF-Token": csrf } });
  if (!response.ok()) {
    const body = await response.text();
    await api.dispose();
    throw new Error(`Failed to list users: ${body}`);
  }
  const data = (await response.json()) as CreatedUser[];
  await api.dispose();
  return data;
}

async function updateUserManager(
  baseURL: string,
  storageState: string,
  userId: number,
  managerId: number,
): Promise<void> {
  const api = await playwrightRequest.newContext({ baseURL, storageState });
  const sessionInfo = await api.get("/auth/session");
  if (!sessionInfo.ok()) {
    const body = await sessionInfo.text();
    await api.dispose();
    throw new Error(`Failed to fetch session: ${body}`);
  }
  const { csrf } = (await sessionInfo.json()) as { csrf: string };
  const response = await api.patch(`/api/v1/users/${userId}`, {
    data: { manager_id: managerId },
    headers: { "X-CSRF-Token": csrf },
  });
  if (!response.ok()) {
    const body = await response.text();
    await api.dispose();
    throw new Error(`Failed to update user manager: ${body}`);
  }
  await api.dispose();
}

export default async function globalSetup(): Promise<void> {
  const apiBaseUrl = process.env.DNA_API_BASE_URL || DEFAULT_API_BASE_URL;
  const testUserDomain = process.env.TEST_USER_DOMAIN || DEFAULT_TEST_USER_DOMAIN;
  const runId = process.env.PLAYWRIGHT_RUN_ID || Date.now().toString();
  const email = process.env.DNA_E2E_EMAIL || `e2e-${runId}@${testUserDomain}`;
  const fullName = process.env.DNA_E2E_FULL_NAME || "E2E Test User";

  const managerEmail = `e2e-manager-${runId}@${testUserDomain}`;
  const hrEmail = `e2e-hr-${runId}@${testUserDomain}`;
  const adminEmail = `e2e-admin-${runId}@${testUserDomain}`;

  const { kid, privateKey } = loadAdminKey();
  const token = makeAdminJwt(privateKey, kid);

  await ensureApiReachable(apiBaseUrl);

  await callJson(apiBaseUrl, token, "/api/admin/users", {
    email: adminEmail,
    full_name: "E2E Admin",
    role: "admin",
  });
  await callJson(apiBaseUrl, token, "/api/admin/users", {
    email: managerEmail,
    full_name: "E2E Manager",
    role: "manager",
  });
  await callJson(apiBaseUrl, token, "/api/admin/users", {
    email: hrEmail,
    full_name: "E2E HR",
    role: "hr",
  });
  await callJson(apiBaseUrl, token, "/api/admin/users", {
    email,
    full_name: fullName,
    role: "employee",
  });

  await impersonateAndSaveState(
    apiBaseUrl,
    token,
    adminEmail,
    "E2E Admin",
    ADMIN_STATE_PATH,
    true,
  );
  await impersonateAndSaveState(apiBaseUrl, token, email, fullName, STORAGE_STATE_PATH);
  await impersonateAndSaveState(apiBaseUrl, token, managerEmail, "E2E Manager", MANAGER_STATE_PATH);
  await impersonateAndSaveState(apiBaseUrl, token, hrEmail, "E2E HR", HR_STATE_PATH);

  const users = await fetchUsersWithAdminSession(apiBaseUrl, ADMIN_STATE_PATH);
  const employeeUser = users.find((user) => user.email === email);
  const managerUser = users.find((user) => user.email === managerEmail);

  if (!employeeUser || !managerUser) {
    throw new Error("Failed to find E2E employee or manager user IDs.");
  }

  await updateUserManager(apiBaseUrl, ADMIN_STATE_PATH, employeeUser.id, managerUser.id);
}
