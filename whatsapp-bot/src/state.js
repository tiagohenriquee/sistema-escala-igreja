import { readFile, writeFile, mkdir } from "node:fs/promises";
import { dirname, join } from "node:path";

import { config } from "./config.js";

// Guardado junto da sessão (mesmo volume persistente).
const STATE_FILE = join(config.authDir, "last_sent.json");

/** ID da última escala enviada automaticamente (evita reenvio pelo agendador). */
export async function getLastSentId() {
  try {
    const raw = await readFile(STATE_FILE, "utf8");
    return JSON.parse(raw).schedule_id ?? null;
  } catch {
    return null;
  }
}

export async function setLastSentId(scheduleId) {
  await mkdir(dirname(STATE_FILE), { recursive: true });
  await writeFile(STATE_FILE, JSON.stringify({ schedule_id: scheduleId, at: new Date().toISOString() }));
}
