import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";

import { config } from "./config.js";

/**
 * Registro local das escalas já enviadas. É a segunda trava contra envio
 * duplicado (a primeira é o status "sent" na API): cobre o caso de o envio
 * ao grupo dar certo e a marcação na API falhar.
 */
const file = () => join(config.stateDir, "sent.json");

async function read() {
  try {
    return JSON.parse(await readFile(file(), "utf8"));
  } catch {
    return {};
  }
}

export async function wasSent(ministrySlug, scheduleId) {
  return ((await read())[ministrySlug] ?? []).includes(scheduleId);
}

export async function rememberSent(ministrySlug, scheduleId) {
  const state = await read();
  // Guarda só os últimos 50 por equipe.
  state[ministrySlug] = [...new Set([...(state[ministrySlug] ?? []), scheduleId])].slice(-50);
  await mkdir(config.stateDir, { recursive: true });
  await writeFile(file(), JSON.stringify(state, null, 2));
}
