import { config } from "./config.js";
import { listGroups } from "./evolution.js";

/** npm run groups — lista os grupos do número conectado, com o JID para o .env. */
try {
  if (!config.evolution.apiKey) throw new Error("Defina EVOLUTION_API_KEY no .env");
  const groups = await listGroups();
  if (groups.length === 0) console.log("Nenhum grupo encontrado para esta instância.");
  for (const g of groups) {
    console.log(`${g.subject}${g.size ? `  (${g.size} membros)` : ""}`);
    console.log(`   ${g.id}\n`);
  }
} catch (err) {
  console.error(`Erro: ${err.message}`);
  process.exit(1);
}
