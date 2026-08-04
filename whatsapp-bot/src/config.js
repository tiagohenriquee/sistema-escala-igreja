import "dotenv/config";

/**
 * Cada ministério tem a sua própria conta na API e o seu próprio grupo de
 * destino. Um ministério só entra no envio agendado se tiver o JID configurado.
 */
const ministries = {
  midia: {
    slug: "midia",
    label: "Mídia",
    user: process.env.ADMIN_USERNAME ?? "admin",
    pass: process.env.ADMIN_PASSWORD ?? "change-me",
    groupJid: process.env.GROUP_JID ?? "",
  },
  louvor: {
    slug: "louvor",
    label: "Louvor",
    user: process.env.LOUVOR_USERNAME ?? "louvor",
    pass: process.env.LOUVOR_PASSWORD ?? "change-me",
    groupJid: process.env.LOUVOR_GROUP_JID ?? "",
  },
};

/**
 * Configuração do bot, lida de variáveis de ambiente (.env em dev).
 */
export const config = {
  // Backend da escala (mesma API usada pelo painel).
  apiBaseUrl: process.env.API_BASE_URL ?? "http://localhost:8000",

  ministries,
  defaultMinistry: "midia",

  // Onde a sessão do WhatsApp é salva. PRECISA ser um volume persistente em produção,
  // senão o QR terá que ser escaneado a cada reinício.
  authDir: process.env.AUTH_DIR ?? "./auth",

  // Servidor HTTP interno do bot.
  port: Number(process.env.PORT ?? 8100),
  // Se definido, exige o header "x-internal-token" nas rotas de envio.
  internalToken: process.env.INTERNAL_TOKEN ?? "",

  // Agendamento (formato cron). Vazio = desligado. Ex.: "0 18 * * 5" = sextas 18h.
  sendCron: process.env.SEND_CRON ?? "",
  timezone: process.env.TZ ?? "America/Sao_Paulo",
};

/** Ministério pelo slug; sem argumento devolve o padrão. */
export function getMinistry(slug) {
  return config.ministries[slug ?? config.defaultMinistry] ?? null;
}

/** Ministérios com grupo de destino configurado — os que o agendador atende. */
export function ministriesWithGroup() {
  return Object.values(config.ministries).filter((m) => m.groupJid);
}
