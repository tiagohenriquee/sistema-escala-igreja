import assert from "node:assert/strict";
import { test } from "node:test";

import { pickScheduleToSend, todayIso } from "../src/backend.js";
import { sendForMinistry } from "../src/send.js";

const ministry = { slug: "midia", label: "Mídia", groupJid: "123@g.us" };

test("escolhe a escala aprovada da semana mais próxima que ainda não terminou", () => {
  const list = [
    { id: 1, status: "approved", week_start_date: "2026-11-16" }, // semana já acabou
    { id: 2, status: "sent", week_start_date: "2026-11-30" },
    { id: 3, status: "approved", week_start_date: "2026-12-07" },
    { id: 4, status: "approved", week_start_date: "2026-11-30" },
    { id: 5, status: "draft", week_start_date: "2026-11-30" },
  ];
  assert.equal(pickScheduleToSend(list, "2026-12-04").id, 4);
  assert.equal(pickScheduleToSend(list, "2026-12-07").id, 3);
  assert.equal(pickScheduleToSend([{ id: 1, status: "draft", week_start_date: "2026-12-07" }], "2026-12-04"), null);
});

test("todayIso usa o fuso configurado", () => {
  // 01:30 UTC de 5/12 ainda é 4/12 em São Paulo (UTC-3).
  assert.equal(todayIso("America/Sao_Paulo", new Date("2026-12-05T01:30:00Z")), "2026-12-04");
});

function fakeDeps({ schedules, alreadySent = false }) {
  const calls = [];
  return {
    calls,
    deps: {
      backend: {
        listSchedules: async () => schedules,
        whatsappMessage: async (_m, id) => `mensagem ${id}`,
        markSent: async (_m, id) => calls.push(["markSent", id]),
      },
      sendText: async (jid, text) => calls.push(["sendText", jid, text]),
      wasSent: async () => alreadySent,
      rememberSent: async (_slug, id) => calls.push(["remember", id]),
    },
  };
}

const today = todayIso();

test("envia, registra e marca na API", async () => {
  const { calls, deps } = fakeDeps({ schedules: [{ id: 9, status: "approved", week_start_date: today }] });
  const line = await sendForMinistry(ministry, deps);
  assert.match(line, /#9/);
  assert.deepEqual(calls, [["sendText", "123@g.us", "mensagem 9"], ["remember", 9], ["markSent", 9]]);
});

test("não reenvia se já foi para o grupo — só marca na API", async () => {
  const { calls, deps } = fakeDeps({
    schedules: [{ id: 9, status: "approved", week_start_date: today }],
    alreadySent: true,
  });
  await sendForMinistry(ministry, deps);
  assert.deepEqual(calls, [["markSent", 9]]);
});

test("sem escala pendente não envia nada", async () => {
  const { calls, deps } = fakeDeps({ schedules: [{ id: 9, status: "sent", week_start_date: today }] });
  assert.match(await sendForMinistry(ministry, deps), /Nenhuma/);
  assert.deepEqual(calls, []);
});
