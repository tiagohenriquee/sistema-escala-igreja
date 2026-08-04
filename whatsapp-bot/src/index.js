import express from "express";
import cron from "node-cron";

import { config, getMinistry, ministriesWithGroup } from "./config.js";
import { connect, getSock, isConnected, listGroups, sendText } from "./whatsapp.js";
import { latestApprovedSchedule, scheduleMessage } from "./backend.js";
import { getLastSentId, setLastSentId } from "./state.js";

/**
 * Resolve o texto a enviar a partir do corpo da requisição / agendamento.
 * Prioridade: message explícita > schedule_id > última escala aprovada.
 * Retorna { message, scheduleId }.
 */
async function resolveMessage(ministry, { message, scheduleId } = {}) {
  if (message) return { message, scheduleId: null };
  if (scheduleId) return { message: await scheduleMessage(ministry, scheduleId), scheduleId };
  const sched = await latestApprovedSchedule(ministry);
  if (!sched) return { message: null, scheduleId: null };
  return { message: await scheduleMessage(ministry, sched.id), scheduleId: sched.id };
}

function requireToken(req, res, next) {
  if (config.internalToken && req.get("x-internal-token") !== config.internalToken) {
    return res.status(401).json({ error: "unauthorized" });
  }
  next();
}

/** Envia a escala de um ministério pelo agendador. Devolve um log legível. */
async function sendScheduled(sock, ministry) {
  const sched = await latestApprovedSchedule(ministry);
  if (!sched) return `⏰ [${ministry.label}] Nenhuma escala aprovada. Pulando.`;
  if ((await getLastSentId(ministry.slug)) === sched.id) {
    return `⏰ [${ministry.label}] Escala #${sched.id} já foi enviada. Pulando.`;
  }
  const message = await scheduleMessage(ministry, sched.id);
  await sendText(sock, ministry.groupJid, message);
  await setLastSentId(ministry.slug, sched.id);
  return `⏰ [${ministry.label}] Escala #${sched.id} enviada para o grupo.`;
}

async function main() {
  await connect(); // imprime o QR na 1ª vez; depois reusa a sessão salva

  const app = express();
  app.use(express.json());

  app.get("/health", (_req, res) => {
    res.json({ status: "ok", whatsapp: isConnected() ? "connected" : "connecting" });
  });

  // Lista os grupos para você descobrir o JID de destino (setup).
  app.get("/groups", requireToken, async (_req, res) => {
    const sock = getSock();
    if (!sock || !isConnected()) return res.status(503).json({ error: "whatsapp não conectado" });
    try {
      res.json(await listGroups(sock));
    } catch (e) {
      res.status(500).json({ error: String(e.message ?? e) });
    }
  });

  // Envia a escala para o grupo. Corpo (todos opcionais):
  //   { ministry?, group_jid?, schedule_id?, message? }
  // Sem ministry, usa o padrão (mídia). Sem schedule_id/message, envia a última
  // escala aprovada daquele ministério.
  app.post("/send", requireToken, async (req, res) => {
    const sock = getSock();
    if (!sock || !isConnected()) return res.status(503).json({ error: "whatsapp não conectado" });

    const ministry = getMinistry(req.body?.ministry);
    if (!ministry) {
      return res.status(400).json({
        error: `ministry inválido. Use um destes: ${Object.keys(config.ministries).join(", ")}`,
      });
    }

    const jid = req.body?.group_jid || ministry.groupJid;
    if (!jid) {
      return res.status(400).json({
        error: `group_jid não definido para "${ministry.slug}" (env GROUP_JID/LOUVOR_GROUP_JID ou no corpo)`,
      });
    }

    try {
      const { message, scheduleId } = await resolveMessage(ministry, {
        message: req.body?.message,
        scheduleId: req.body?.schedule_id,
      });
      if (!message) return res.status(404).json({ error: "nenhuma escala aprovada encontrada" });

      await sendText(sock, jid, message);
      if (scheduleId) await setLastSentId(ministry.slug, scheduleId);
      res.json({ ok: true, ministry: ministry.slug, group_jid: jid, schedule_id: scheduleId });
    } catch (e) {
      res.status(500).json({ error: String(e.message ?? e) });
    }
  });

  app.listen(config.port, () => {
    console.log(`🤖 Bot HTTP ouvindo em http://localhost:${config.port}`);
  });

  // Agendamento opcional: envia a última escala aprovada de cada ministério com
  // grupo configurado, pulando as que já foram enviadas (idempotência simples
  // via arquivo).
  if (config.sendCron) {
    if (!cron.validate(config.sendCron)) {
      console.error(`⏰ SEND_CRON inválido: "${config.sendCron}". Agendamento desligado.`);
    } else {
      cron.schedule(
        config.sendCron,
        async () => {
          const sock = getSock();
          if (!sock || !isConnected()) return console.log("⏰ Agendado, mas WhatsApp não conectado. Pulando.");
          const targets = ministriesWithGroup();
          if (targets.length === 0) {
            return console.log("⏰ Agendado, mas nenhum grupo definido (GROUP_JID/LOUVOR_GROUP_JID). Pulando.");
          }
          for (const ministry of targets) {
            try {
              console.log(await sendScheduled(sock, ministry));
            } catch (e) {
              console.error(`⏰ [${ministry.label}] Erro no envio agendado:`, e);
            }
          }
        },
        { timezone: config.timezone }
      );
      const labels = ministriesWithGroup().map((m) => m.label).join(", ") || "nenhum grupo definido";
      console.log(`⏰ Agendamento ativo: "${config.sendCron}" (${config.timezone}) — ${labels}`);
    }
  }
}

main().catch((e) => {
  console.error("Falha ao iniciar o bot:", e);
  process.exit(1);
});
