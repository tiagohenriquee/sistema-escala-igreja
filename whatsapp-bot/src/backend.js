import { config } from "./config.js";

/**
 * Cliente do backend da escala. Cada ministério autentica com as suas próprias
 * credenciais (as mesmas do painel) e tem o seu token reaproveitado, renovado
 * em caso de 401.
 */
const tokens = new Map();

async function login(ministry) {
  const res = await fetch(`${config.apiBaseUrl}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: ministry.user, password: ministry.pass }),
  });
  if (!res.ok) {
    throw new Error(
      `Login no backend falhou para "${ministry.slug}" (${res.status}). Confira usuário/senha.`
    );
  }
  const token = (await res.json()).access_token;
  tokens.set(ministry.slug, token);
  return token;
}

async function apiGet(ministry, path) {
  let token = tokens.get(ministry.slug) ?? (await login(ministry));
  let res = await fetch(`${config.apiBaseUrl}${path}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (res.status === 401) {
    token = await login(ministry);
    res = await fetch(`${config.apiBaseUrl}${path}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  }
  if (!res.ok) throw new Error(`GET ${path} -> ${res.status}`);
  return res.json();
}

/** Escala aprovada mais recente do ministério. */
export async function latestApprovedSchedule(ministry) {
  const list = await apiGet(ministry, "/schedules");
  const approved = list.filter((s) => s.status === "approved");
  if (approved.length === 0) return null;
  approved.sort((a, b) => new Date(b.week_start_date) - new Date(a.week_start_date));
  return approved[0];
}

/** Texto pronto da mensagem do WhatsApp para uma escala do ministério. */
export async function scheduleMessage(ministry, scheduleId) {
  const preview = await apiGet(ministry, `/schedules/${scheduleId}/whatsapp-preview`);
  return preview.message;
}
