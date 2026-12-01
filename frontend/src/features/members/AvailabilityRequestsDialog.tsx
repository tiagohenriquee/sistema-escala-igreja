import { useMemo, useState } from "react";
import { CheckCircle2, Clock, Link2, Loader2, MessageCircle, Send } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  availabilityMessage,
  availabilityRequestStatus,
  availabilityUrl,
  whatsappShareUrl,
  type AvailabilityRequestStatus,
} from "@/lib/availability-link";
import { api } from "@/services/api";
import type { Member } from "@/types";

type Props = {
  open: boolean;
  members: Member[];
  onClose: () => void;
  /** Integrante atualizado (link gerado ou envio registrado). */
  onMemberChanged: (member: Partial<Member> & { id: number }) => void;
};

// Primeiro quem precisa de ação, por último quem já respondeu.
const ORDER: Record<AvailabilityRequestStatus, number> = { no_link: 0, not_sent: 1, waiting: 2, answered: 3 };

const STATUS_BADGE: Record<AvailabilityRequestStatus, { label: string; className: string }> = {
  no_link: { label: "Sem link", className: "bg-muted text-muted-foreground" },
  not_sent: { label: "Não enviado", className: "bg-muted text-muted-foreground" },
  waiting: { label: "Aguardando", className: "border-warning/20 bg-warning/10 text-warning" },
  answered: { label: "Respondeu", className: "border-success/20 bg-success/10 text-success" },
};

function shortDate(value: string | null | undefined) {
  if (!value) return null;
  return new Date(value).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

export function AvailabilityRequestsDialog({ open, members, onClose, onMemberChanged }: Props) {
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const rows = useMemo(
    () =>
      members
        .filter((member) => member.is_active)
        .map((member) => ({ member, status: availabilityRequestStatus(member) }))
        .sort((a, b) => ORDER[a.status] - ORDER[b.status] || a.member.name.localeCompare(b.member.name, "pt-BR")),
    [members]
  );

  const count = (status: AvailabilityRequestStatus) => rows.filter((row) => row.status === status).length;
  const answered = count("answered");
  const waiting = count("waiting");
  const withoutLink = count("no_link");

  async function generateMissing() {
    setGenerating(true);
    setError(null);
    try {
      const created = await api.createMissingAvailabilityLinks();
      created.forEach(({ member_id, token }) =>
        onMemberChanged({ id: member_id, availability_token: token, availability_requested_at: null })
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível gerar os links");
    } finally {
      setGenerating(false);
    }
  }

  async function markSent(member: Member) {
    // O WhatsApp já abriu em outra aba; aqui só registramos o envio.
    try {
      const updated = await api.markAvailabilityRequested(member.id);
      onMemberChanged(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível registrar o envio");
    }
  }

  return (
    <Dialog open={open} onOpenChange={(value) => !value && onClose()}>
      <DialogContent className="flex max-h-[90vh] flex-col sm:max-w-[560px]">
        <DialogHeader>
          <DialogTitle>Pedir disponibilidade</DialogTitle>
          <DialogDescription>
            Envie o link para cada integrante pelo WhatsApp. Quem salvar pelo link depois do envio aparece como
            "Respondeu".
          </DialogDescription>
        </DialogHeader>

        <div className="grid grid-cols-3 gap-2 text-center">
          <div className="rounded-lg border border-border p-2">
            <p className="text-xl font-semibold text-success">{answered}</p>
            <p className="text-xs text-muted-foreground">responderam</p>
          </div>
          <div className="rounded-lg border border-border p-2">
            <p className="text-xl font-semibold text-warning">{waiting}</p>
            <p className="text-xs text-muted-foreground">aguardando</p>
          </div>
          <div className="rounded-lg border border-border p-2">
            <p className="text-xl font-semibold text-muted-foreground">{rows.length - answered - waiting}</p>
            <p className="text-xs text-muted-foreground">não enviados</p>
          </div>
        </div>

        {withoutLink > 0 && (
          <div className="flex flex-col gap-2 rounded-lg border border-dashed border-border p-3 text-sm sm:flex-row sm:items-center sm:justify-between">
            <p className="text-muted-foreground">
              {withoutLink === 1 ? "1 integrante ainda não tem link." : `${withoutLink} integrantes ainda não têm link.`}
            </p>
            <Button size="sm" onClick={generateMissing} disabled={generating}>
              {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Link2 className="h-4 w-4" />}
              Gerar links que faltam
            </Button>
          </div>
        )}

        {error && (
          <p role="alert" className="rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
            {error}
          </p>
        )}

        <ul className="-mx-1 min-h-0 flex-1 divide-y divide-border overflow-y-auto px-1">
          {rows.map(({ member, status }) => {
            const badge = STATUS_BADGE[status];
            const detail =
              status === "answered"
                ? `Salvou em ${shortDate(member.availability_self_updated_at)}`
                : status === "waiting"
                  ? `Enviado em ${shortDate(member.availability_requested_at)}`
                  : !member.phone && status !== "no_link"
                    ? "Sem telefone: o WhatsApp pede para escolher o contato"
                    : null;
            return (
              <li key={member.id} className="flex items-center gap-3 py-2.5">
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium">{member.name}</p>
                  <div className="mt-1 flex min-w-0 items-center gap-2">
                    <Badge variant="secondary" className={`shrink-0 ${badge.className}`}>
                      {status === "answered" ? (
                        <CheckCircle2 className="mr-1 h-3 w-3" />
                      ) : status === "waiting" ? (
                        <Clock className="mr-1 h-3 w-3" />
                      ) : null}
                      {badge.label}
                    </Badge>
                    {detail && <span className="truncate text-xs text-muted-foreground">{detail}</span>}
                  </div>
                </div>
                {member.availability_token ? (
                  <Button asChild size="sm" variant={status === "not_sent" ? "default" : "outline"} className="shrink-0">
                    <a
                      href={whatsappShareUrl(
                        member.phone,
                        availabilityMessage(member.name, availabilityUrl(member.availability_token))
                      )}
                      target="_blank"
                      rel="noopener noreferrer"
                      onClick={() => markSent(member)}
                    >
                      {status === "not_sent" ? <Send className="h-4 w-4" /> : <MessageCircle className="h-4 w-4" />}
                      {status === "not_sent" ? "Enviar" : status === "waiting" ? "Reenviar" : "Pedir de novo"}
                    </a>
                  </Button>
                ) : (
                  <span className="w-[104px] shrink-0" />
                )}
              </li>
            );
          })}
          {rows.length === 0 && (
            <li className="py-8 text-center text-sm text-muted-foreground">Nenhum integrante ativo.</li>
          )}
        </ul>
      </DialogContent>
    </Dialog>
  );
}
