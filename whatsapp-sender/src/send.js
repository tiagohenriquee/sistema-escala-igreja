import { backend, pickScheduleToSend } from "./backend.js";
import { sendText } from "./evolution.js";
import { rememberSent, wasSent } from "./state.js";

/**
 * Envia a escala da equipe para o grupo, se houver uma aprovada e ainda não
 * enviada. Devolve uma linha de log. `deps` existe para os testes.
 */
export async function sendForMinistry(ministry, deps = { backend, sendText, wasSent, rememberSent }) {
  const schedules = await deps.backend.listSchedules(ministry);
  const schedule = pickScheduleToSend(schedules);
  if (!schedule) return `[${ministry.label}] Nenhuma escala aprovada pendente de envio.`;

  if (await deps.wasSent(ministry.slug, schedule.id)) {
    // Já foi para o grupo; só faltou marcar na API.
    await deps.backend.markSent(ministry, schedule.id);
    return `[${ministry.label}] Escala #${schedule.id} já tinha sido enviada — marcada como enviada.`;
  }

  const message = await deps.backend.whatsappMessage(ministry, schedule.id);
  await deps.sendText(ministry.groupJid, message);
  await deps.rememberSent(ministry.slug, schedule.id);
  await deps.backend.markSent(ministry, schedule.id);
  return `[${ministry.label}] Escala #${schedule.id} (semana ${schedule.week_start_date}) enviada para o grupo.`;
}
