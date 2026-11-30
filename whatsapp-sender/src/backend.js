import { config } from "./config.js";
import { HttpError, requestJson } from "./http.js";

/** Token por equipe, reaproveitado e renovado quando expira (401). */
const tokens = new Map();

async function login(ministry) {
  const data = await requestJson(`${config.apiBaseUrl}/auth/login`, {
    method: "POST",
    body: { username: ministry.user, password: ministry.pass },
  });
  tokens.set(ministry.slug, data.access_token);
  return data.access_token;
}

async function api(ministry, path, { method = "GET" } = {}) {
  const call = (token) =>
    requestJson(`${config.apiBaseUrl}${path}`, { method, headers: { Authorization: `Bearer ${token}` } });
  try {
    return await call(tokens.get(ministry.slug) ?? (await login(ministry)));
  } catch (err) {
    if (err instanceof HttpError && err.status === 401) return call(await login(ministry));
    throw err;
  }
}

/** "AAAA-MM-DD" de hoje no fuso configurado. */
export function todayIso(timeZone = config.timezone, now = new Date()) {
  return new Intl.DateTimeFormat("en-CA", { timeZone, year: "numeric", month: "2-digit", day: "2-digit" }).format(now);
}

function addDays(iso, days) {
  const d = new Date(`${iso}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

/**
 * Escolhe a escala a enviar: aprovada (ainda não enviada) cuja semana não
 * terminou. Entre várias, a da semana mais próxima.
 */
export function pickScheduleToSend(schedules, today = todayIso()) {
  return (
    schedules
      .filter((s) => s.status === "approved" && addDays(s.week_start_date, 6) >= today)
      .sort((a, b) => a.week_start_date.localeCompare(b.week_start_date))[0] ?? null
  );
}

export const backend = {
  listSchedules: (ministry) => api(ministry, "/schedules"),
  whatsappMessage: async (ministry, scheduleId) =>
    (await api(ministry, `/schedules/${scheduleId}/whatsapp-preview`)).message,
  markSent: (ministry, scheduleId) => api(ministry, `/schedules/${scheduleId}/mark-sent`, { method: "POST" }),
};
