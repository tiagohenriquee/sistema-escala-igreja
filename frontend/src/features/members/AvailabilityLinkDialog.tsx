import { useEffect, useState } from "react";
import { Check, Copy, Link2, Loader2, MessageCircle, RefreshCw, Unlink } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { availabilityMessage, availabilityUrl, whatsappShareUrl } from "@/lib/availability-link";
import { api } from "@/services/api";
import type { Member } from "@/types";

type Props = {
  member: Member | null;
  onClose: () => void;
  /** Avisa a página para atualizar o integrante (token novo/removido ou envio registrado). */
  onChanged: (patch: Partial<Member> & { id: number }) => void;
};

function formatDate(value: string | null | undefined) {
  if (!value) return null;
  return new Date(value).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

export function AvailabilityLinkDialog({ member, onClose, onChanged }: Props) {
  const [busy, setBusy] = useState<"create" | "revoke" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [confirmRegenerate, setConfirmRegenerate] = useState(false);

  useEffect(() => {
    setError(null);
    setCopied(false);
    setConfirmRegenerate(false);
  }, [member?.id]);

  const token = member?.availability_token ?? null;
  const url = token ? availabilityUrl(token) : "";
  const updatedAt = formatDate(member?.availability_self_updated_at);

  async function create() {
    if (!member) return;
    setBusy("create");
    setError(null);
    try {
      const { token: newToken } = await api.createAvailabilityLink(member.id);
      onChanged({ id: member.id, availability_token: newToken, availability_requested_at: null });
      setConfirmRegenerate(false);
      setCopied(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível gerar o link");
    } finally {
      setBusy(null);
    }
  }

  async function revoke() {
    if (!member) return;
    setBusy("revoke");
    setError(null);
    try {
      await api.revokeAvailabilityLink(member.id);
      onChanged({ id: member.id, availability_token: null, availability_requested_at: null });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível desativar o link");
    } finally {
      setBusy(null);
    }
  }

  /** Registra que o link foi enviado: o integrante passa a contar como "aguardando resposta". */
  async function markSent() {
    if (!member) return;
    try {
      onChanged(await api.markAvailabilityRequested(member.id));
    } catch {
      // Não atrapalha o envio; só deixa de aparecer como "aguardando".
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
      void markSent();
    } catch {
      setError("Não consegui copiar. Selecione o link e copie manualmente.");
    }
  }

  return (
    <Dialog open={member !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-[480px]">
        <DialogHeader>
          <DialogTitle>Link de disponibilidade</DialogTitle>
          <DialogDescription>
            {member?.name} abre o link no celular, marca os dias em que pode servir e salva — sem
            precisar de login. O que for salvo aparece direto na tela de Disponibilidade.
          </DialogDescription>
        </DialogHeader>

        {token ? (
          <div className="space-y-4">
            <div className="flex gap-2">
              <Input readOnly value={url} onFocus={(e) => e.currentTarget.select()} className="font-mono text-base md:text-xs" />
              <Button type="button" variant="outline" onClick={copy} className="shrink-0">
                {copied ? <Check className="h-4 w-4 text-success" /> : <Copy className="h-4 w-4" />}
                {copied ? "Copiado" : "Copiar"}
              </Button>
            </div>

            <Button asChild className="w-full">
              <a
                href={whatsappShareUrl(member?.phone, availabilityMessage(member?.name ?? "", url))}
                target="_blank"
                rel="noopener noreferrer"
                onClick={() => void markSent()}
              >
                <MessageCircle className="h-4 w-4" />
                Enviar pelo WhatsApp
              </a>
            </Button>

            <p className="text-xs text-muted-foreground">
              {updatedAt
                ? `Última atualização feita pelo integrante: ${updatedAt}.`
                : "O integrante ainda não salvou nada por este link."}{" "}
              Quem tiver o link consegue alterar a disponibilidade dele — envie só para a própria pessoa.
            </p>

            {confirmRegenerate ? (
              <div className="rounded-lg border border-warning/30 bg-warning/10 p-3 text-sm">
                <p className="text-foreground">O link atual vai parar de funcionar. Continuar?</p>
                <div className="mt-3 flex gap-2">
                  <Button size="sm" onClick={create} disabled={busy !== null}>
                    {busy === "create" && <Loader2 className="h-4 w-4 animate-spin" />}
                    Gerar novo link
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => setConfirmRegenerate(false)}>
                    Cancelar
                  </Button>
                </div>
              </div>
            ) : null}
          </div>
        ) : (
          <div className="flex flex-col items-center gap-3 rounded-lg border border-dashed border-border py-8 text-center">
            <Link2 className="h-8 w-8 text-muted-foreground/60" />
            <p className="max-w-xs text-sm text-muted-foreground">
              Este integrante ainda não tem link. Gere um e envie para ele pelo WhatsApp.
            </p>
          </div>
        )}

        {error && (
          <p role="alert" className="rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
            {error}
          </p>
        )}

        <DialogFooter className="gap-2 sm:justify-between">
          {token ? (
            <>
              <Button variant="ghost" onClick={revoke} disabled={busy !== null} className="text-destructive hover:text-destructive">
                {busy === "revoke" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Unlink className="h-4 w-4" />}
                Desativar link
              </Button>
              <Button variant="outline" onClick={() => setConfirmRegenerate(true)} disabled={busy !== null || confirmRegenerate}>
                <RefreshCw className="h-4 w-4" />
                Gerar novo link
              </Button>
            </>
          ) : (
            <Button onClick={create} disabled={busy !== null} className="w-full sm:w-auto sm:ml-auto">
              {busy === "create" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Link2 className="h-4 w-4" />}
              Gerar link
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
