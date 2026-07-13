import { connect, getSock, isConnected, listGroups } from "./whatsapp.js";

/**
 * Utilitário de setup: conecta (pareia na 1ª vez) e imprime os grupos
 * com seus JIDs, para você copiar o do grupo de destino em GROUP_JID.
 *   npm run groups
 */
async function main() {
  await connect();

  // Espera a conexão abrir (até ~60s).
  for (let i = 0; i < 120 && !isConnected(); i++) {
    await new Promise((r) => setTimeout(r, 500));
  }
  if (!isConnected()) {
    console.error("Não conectou a tempo. Rode de novo e escaneie o QR.");
    process.exit(1);
  }

  const groups = await listGroups(getSock());
  console.log("\n=== Seus grupos ===\n");
  for (const g of groups) {
    console.log(`${g.subject}  (${g.size ?? "?"} membros)`);
    console.log(`   GROUP_JID=${g.id}\n`);
  }
  process.exit(0);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
