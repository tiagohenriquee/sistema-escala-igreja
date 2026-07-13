import { config } from "./config.js";

/**
 * Cliente do backend da escala. Autentica com as credenciais de admin
 * (mesmas do painel) e reaproveita o token, renovando em caso de 401.
 */
let token = null;

async function login() {
  const res = await fetch(`${config.apiBaseUrl}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: config.adminUser, password: config.adminPass }),
  });
  if (!res.ok) {
    throw new Error(`Login no backend falhou (${res.status}). Confira ADMIN_USERNAME/ADMIN_PASSWORD.`);
  }
  token = (await res.json()).access_token;
}

async function apiGet(path) {
  if (!token) await login();
  let res = await fetch(`${config.apiBaseUrl}${path}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (res.status === 401) {
    await login();
    res = await fetch(`${config.apiBaseUrl}${path}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  }
  if (!res.ok) throw new Error(`GET ${path} -> ${res.status}`);
  return res.json();
}

/** Escala aprovada mais recente (a que ainda não foi enviada tem prioridade). */
export async function latestApprovedSchedule() {
  const list = await apiGet("/schedules");
  const approved = list.filter((s) => s.status === "approved");
  if (approved.length === 0) return null;
  approved.sort((a, b) => new Date(b.week_start_date) - new Date(a.week_start_date));
  return approved[0];
}

/** Texto pronto da mensagem do WhatsApp para uma escala. */
export async function scheduleMessage(scheduleId) {
  const preview = await apiGet(`/schedules/${scheduleId}/whatsapp-preview`);
  return preview.message;
}
