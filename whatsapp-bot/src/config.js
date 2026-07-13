import "dotenv/config";

/**
 * Configuração do bot, lida de variáveis de ambiente (.env em dev).
 */
export const config = {
  // Backend da escala (mesma API usada pelo painel).
  apiBaseUrl: process.env.API_BASE_URL ?? "http://localhost:8000",
  adminUser: process.env.ADMIN_USERNAME ?? "admin",
  adminPass: process.env.ADMIN_PASSWORD ?? "change-me",

  // Onde a sessão do WhatsApp é salva. PRECISA ser um volume persistente em produção,
  // senão o QR terá que ser escaneado a cada reinício.
  authDir: process.env.AUTH_DIR ?? "./auth",

  // Servidor HTTP interno do bot.
  port: Number(process.env.PORT ?? 8100),
  // Se definido, exige o header "x-internal-token" nas rotas de envio.
  internalToken: process.env.INTERNAL_TOKEN ?? "",

  // Grupo de destino (JID no formato ...@g.us). Use `npm run groups` para descobrir.
  groupJid: process.env.GROUP_JID ?? "",

  // Agendamento (formato cron). Vazio = desligado. Ex.: "0 18 * * 5" = sextas 18h.
  sendCron: process.env.SEND_CRON ?? "",
  timezone: process.env.TZ ?? "America/Sao_Paulo",
};
