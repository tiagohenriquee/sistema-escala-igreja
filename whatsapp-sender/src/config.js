import "dotenv/config";

const env = (name, fallback = "") => (process.env[name] ?? fallback).trim();

/**
 * Cada equipe usa um login próprio na API (recomendado: um usuário só para o
 * envio, ex.: "bot.midia", criado no painel em Usuários) e o seu grupo.
 * Equipe sem GROUP_JID fica fora do envio.
 */
const ministries = {
  midia: {
    slug: "midia",
    label: "Mídia",
    user: env("MIDIA_USERNAME", env("ADMIN_USERNAME")),
    pass: env("MIDIA_PASSWORD", env("ADMIN_PASSWORD")),
    groupJid: env("MIDIA_GROUP_JID", env("GROUP_JID")),
  },
  louvor: {
    slug: "louvor",
    label: "Louvor",
    user: env("LOUVOR_USERNAME"),
    pass: env("LOUVOR_PASSWORD"),
    groupJid: env("LOUVOR_GROUP_JID"),
  },
};

export const config = {
  // API da escala (a mesma do painel). Em produção: https://escala-backend.onrender.com
  apiBaseUrl: env("API_BASE_URL", "http://localhost:8000").replace(/\/+$/, ""),

  evolution: {
    // De dentro do Docker, a Evolution da sua máquina é http://host.docker.internal:8085
    url: env("EVOLUTION_URL", "http://localhost:8085").replace(/\/+$/, ""),
    apiKey: env("EVOLUTION_API_KEY"),
    instance: env("EVOLUTION_INSTANCE", "ibroca"),
  },

  ministries,

  // Quando enviar (cron). Ex.: "0 18 * * 5" = sextas às 18h.
  sendCron: env("SEND_CRON", "0 18 * * 5"),
  timezone: env("TZ", "America/Sao_Paulo"),

  // Onde guardar quais escalas já foram enviadas (use um volume no Docker).
  stateDir: env("STATE_DIR", "./data"),

  // O Render free "dorme": o primeiro pedido pode levar ~1 min.
  requestTimeoutMs: Number(env("REQUEST_TIMEOUT_MS", "90000")),
  retries: Number(env("REQUEST_RETRIES", "3")),
};

/** Equipes prontas para envio (com login e grupo configurados). */
export function enabledMinistries() {
  return Object.values(config.ministries).filter((m) => m.groupJid && m.user && m.pass);
}

export function getMinistry(slug) {
  return config.ministries[slug] ?? null;
}

/** Problemas de configuração que impedem o envio (lista vazia = ok). */
export function configProblems() {
  const problems = [];
  if (!config.evolution.apiKey) problems.push("EVOLUTION_API_KEY não definida");
  if (!config.evolution.instance) problems.push("EVOLUTION_INSTANCE não definida");
  for (const m of Object.values(config.ministries)) {
    if (m.groupJid && (!m.user || !m.pass)) {
      problems.push(`${m.label}: grupo definido, mas falta usuário/senha da API`);
    }
    if (m.groupJid && !m.groupJid.endsWith("@g.us")) {
      problems.push(`${m.label}: o JID do grupo deve terminar em @g.us (use "npm run groups")`);
    }
  }
  if (enabledMinistries().length === 0) problems.push("Nenhuma equipe com grupo configurado");
  return problems;
}
