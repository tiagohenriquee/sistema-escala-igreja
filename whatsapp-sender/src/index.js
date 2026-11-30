import cron from "node-cron";

import { config, configProblems, enabledMinistries } from "./config.js";
import { connectionState } from "./evolution.js";
import { sendForMinistry } from "./send.js";

const log = (...args) => console.log(new Date().toISOString(), ...args);

async function runOnce() {
  try {
    const state = await connectionState();
    if (state !== "open") {
      log(`⚠️  WhatsApp da instância "${config.evolution.instance}" não está conectado (estado: ${state}). Pulando.`);
      return;
    }
  } catch (err) {
    log(`⚠️  Evolution API indisponível em ${config.evolution.url}: ${err.message}. Pulando.`);
    return;
  }
  for (const ministry of enabledMinistries()) {
    try {
      log("📤", await sendForMinistry(ministry));
    } catch (err) {
      log(`❌ [${ministry.label}] Falha no envio: ${err.message}`);
    }
  }
}

function main() {
  const problems = configProblems();
  if (problems.length) {
    for (const p of problems) console.error(`Configuração: ${p}`);
    process.exit(1);
  }
  if (!cron.validate(config.sendCron)) {
    console.error(`SEND_CRON inválido: "${config.sendCron}"`);
    process.exit(1);
  }

  cron.schedule(config.sendCron, runOnce, { timezone: config.timezone });
  const teams = enabledMinistries().map((m) => m.label).join(", ");
  log(`⏰ Envio agendado: "${config.sendCron}" (${config.timezone}) — equipes: ${teams}`);
  log(`   API: ${config.apiBaseUrl} · Evolution: ${config.evolution.url} (instância ${config.evolution.instance})`);

  connectionState()
    .then((s) => log(`📱 WhatsApp: ${s === "open" ? "conectado" : `estado ${s}`}`))
    .catch((e) => log(`⚠️  Não consegui falar com a Evolution agora: ${e.message}`));
}

main();
