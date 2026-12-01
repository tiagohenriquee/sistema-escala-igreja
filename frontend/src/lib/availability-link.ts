import type { Member } from "@/types";

/**
 * Situação do integrante na rodada de disponibilidade:
 * - no_link: ainda não tem link;
 * - not_sent: tem link, mas ninguém registrou o envio;
 * - waiting: o link foi enviado e ele não salvou nada depois disso;
 * - answered: salvou pelo link depois do último envio.
 */
export type AvailabilityRequestStatus = "no_link" | "not_sent" | "waiting" | "answered";

export function availabilityRequestStatus(
  member: Pick<Member, "availability_token" | "availability_requested_at" | "availability_self_updated_at">
): AvailabilityRequestStatus {
  if (!member.availability_token) return "no_link";
  const requested = member.availability_requested_at ? Date.parse(member.availability_requested_at) : null;
  const answered = member.availability_self_updated_at ? Date.parse(member.availability_self_updated_at) : null;
  if (requested === null) return answered === null ? "not_sent" : "answered";
  return answered !== null && answered >= requested ? "answered" : "waiting";
}

/** Endereço do link pessoal de disponibilidade (mesmo site em que o painel está aberto). */
export function availabilityUrl(token: string, origin: string = window.location.origin): string {
  return `${origin}/d/${token}`;
}

/**
 * Telefone em formato do WhatsApp (só dígitos, com DDI).
 * Números brasileiros sem DDI (10 ou 11 dígitos) ganham o 55. Devolve null se não der.
 */
export function whatsappNumber(phone: string | null | undefined): string | null {
  const digits = (phone ?? "").replace(/\D/g, "").replace(/^0+/, "");
  if (digits.length === 10 || digits.length === 11) return `55${digits}`;
  if (digits.length >= 12 && digits.length <= 15) return digits;
  return null;
}

export function availabilityMessage(name: string, url: string): string {
  const firstName = name.trim().split(/\s+/)[0] || name;
  return (
    `Olá, ${firstName}! Marque aqui em quais dias você pode servir na escala:\n${url}\n\n` +
    "É só tocar nos dias e salvar. Pode voltar no mesmo link quando quiser mudar."
  );
}

/** Link wa.me: abre a conversa com o integrante (ou a escolha de contato, sem telefone). */
export function whatsappShareUrl(phone: string | null | undefined, text: string): string {
  const number = whatsappNumber(phone);
  const query = `text=${encodeURIComponent(text)}`;
  return number ? `https://wa.me/${number}?${query}` : `https://wa.me/?${query}`;
}
