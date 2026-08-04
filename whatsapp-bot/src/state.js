import { readFile, writeFile, mkdir } from "node:fs/promises";
import { dirname, join } from "node:path";

import { config } from "./config.js";

// Guardado junto da sessão (mesmo volume persistente).
const STATE_FILE = join(config.authDir, "last_sent.json");

async function readState() {
  try {
    return JSON.parse(await readFile(STATE_FILE, "utf8"));
  } catch {
    return {};
  }
}

/** ID da última escala enviada automaticamente (evita reenvio pelo agendador). */
export async function getLastSentId(ministrySlug) {
  const state = await readState();
  // Formato antigo (um único ministério) guardava schedule_id na raiz.
  if (ministrySlug === config.defaultMinistry && state.schedule_id != null) {
    return state.schedule_id;
  }
  return state[ministrySlug]?.schedule_id ?? null;
}

export async function setLastSentId(ministrySlug, scheduleId) {
  const state = await readState();
  delete state.schedule_id;
  delete state.at;
  state[ministrySlug] = { schedule_id: scheduleId, at: new Date().toISOString() };
  await mkdir(dirname(STATE_FILE), { recursive: true });
  await writeFile(STATE_FILE, JSON.stringify(state));
}
