// What the server lets the login page show before anyone signs in (backend: GET /api/public-config).
import { api } from "./api";

/** "บัญชีทดลอง: user / pass, …" or "" when there is nothing to show. */
export function demoLine(logins) {
  if (!logins?.length) return "";
  return "บัญชีทดลอง: " + logins.map((l) => `${l.username} / ${l.password}`).join(", ");
}

/** The config, or null when the server cannot say (the login page then shows no demo accounts). */
export async function loadPublicConfig() {
  try { return await api("/api/public-config"); } catch { return null; }
}
