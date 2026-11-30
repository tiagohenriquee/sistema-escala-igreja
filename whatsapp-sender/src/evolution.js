import { config } from "./config.js";
import { requestJson } from "./http.js";

/** Cliente mínimo da Evolution API v2. */
function call(path, options = {}) {
  const { url, apiKey } = config.evolution;
  return requestJson(`${url}${path}`, { ...options, headers: { apikey: apiKey, ...(options.headers ?? {}) } });
}

const instance = () => encodeURIComponent(config.evolution.instance);

/** Estado da conexão do WhatsApp na instância ("open" = conectado). */
export async function connectionState() {
  const data = await call(`/instance/connectionState/${instance()}`, { retries: 1 });
  return data?.instance?.state ?? data?.state ?? "unknown";
}

/** Grupos de que o número participa: [{ id, subject, size }]. */
export async function listGroups() {
  const data = await call(`/group/fetchAllGroups/${instance()}?getParticipants=false`);
  return (Array.isArray(data) ? data : [])
    .map((g) => ({ id: g.id, subject: g.subject ?? "(sem nome)", size: g.size ?? null }))
    .sort((a, b) => a.subject.localeCompare(b.subject));
}

/** Envia texto para um grupo (…@g.us) ou número. Não repete em erro: evita duplicar no grupo. */
export function sendText(jid, text) {
  return call(`/message/sendText/${instance()}`, {
    method: "POST",
    body: { number: jid, text },
    retries: 1,
  });
}
