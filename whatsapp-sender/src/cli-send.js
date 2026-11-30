import { configProblems, enabledMinistries, getMinistry } from "./config.js";
import { sendForMinistry } from "./send.js";

/**
 * npm run send            → envia agora para todas as equipes configuradas
 * npm run send -- louvor  → só para uma equipe
 * Respeita as mesmas regras do agendamento (não reenvia escala já enviada).
 */
const slug = process.argv[2];
const problems = configProblems();
if (problems.length) {
  for (const p of problems) console.error(`Configuração: ${p}`);
  process.exit(1);
}

const targets = slug ? [getMinistry(slug)].filter(Boolean) : enabledMinistries();
if (targets.length === 0) {
  console.error(`Equipe desconhecida ou sem grupo: "${slug}". Use midia ou louvor.`);
  process.exit(1);
}

let failed = false;
for (const ministry of targets) {
  try {
    console.log(await sendForMinistry(ministry));
  } catch (err) {
    failed = true;
    console.error(`[${ministry.label}] Falha: ${err.message}`);
  }
}
process.exit(failed ? 1 : 0);
