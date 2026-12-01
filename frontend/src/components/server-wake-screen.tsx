import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { AlertTriangle, CalendarDays, Check, Database, Loader2, RefreshCw, Server, Sparkles } from "lucide-react";

import { cn } from "@/lib/utils";
import { ensureServerAwake, retryServer, serverStatus, type ServerPhase } from "@/lib/server-status";
import { Button } from "@/components/ui/button";

/** Tempo típico de um "acordar" no plano gratuito — usado só para a barra estimada. */
const TYPICAL_WAKE_S = 50;

type Step = { key: "server" | "database" | "ready"; label: string; icon: typeof Server };

const STEPS: Step[] = [
  { key: "server", label: "Iniciando o servidor", icon: Server },
  { key: "database", label: "Conectando ao banco de dados", icon: Database },
  { key: "ready", label: "Abrindo o painel", icon: Sparkles },
];

function stepIndex(phase: ServerPhase | "ready"): number {
  if (phase === "database") return 1;
  if (phase === "ready") return 2;
  return 0;
}

/**
 * Tela cheia exibida enquanto a API acorda. Fica por cima de tudo (login ou painel)
 * e some sozinha quando o servidor e o banco respondem.
 */
export function ServerWakeScreen() {
  const { phase, startedAt } = useSyncExternalStore(serverStatus.subscribe, serverStatus.get);

  // Verifica assim que o app abre — enquanto isso a pessoa já pode ver a tela por baixo.
  useEffect(() => {
    void ensureServerAwake();
  }, []);

  // Ao terminar, mostra "pronto" por um instante e só então some (sem corte seco).
  const [finishing, setFinishing] = useState(false);
  const wasVisible = useRef(false);
  useEffect(() => {
    if (phase !== "idle") {
      wasVisible.current = true;
      setFinishing(false);
      return;
    }
    if (!wasVisible.current) return;
    wasVisible.current = false;
    setFinishing(true);
    const timer = window.setTimeout(() => setFinishing(false), 900);
    return () => window.clearTimeout(timer);
  }, [phase]);

  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (phase === "idle") return;
    const timer = window.setInterval(() => setNow(Date.now()), 500);
    return () => window.clearInterval(timer);
  }, [phase]);

  if (phase === "idle" && !finishing) return null;

  const elapsed = startedAt ? Math.max(0, Math.floor((now - startedAt) / 1000)) : 0;
  const current = finishing ? "ready" : phase;
  // Barra estimada: avança rápido no começo e desacelera, sem nunca "chegar" antes da hora.
  const progress = finishing ? 100 : Math.min(95, 8 + 87 * (1 - Math.exp(-elapsed / (TYPICAL_WAKE_S / 2.5))));

  return (
    <div
      role="status"
      aria-live="polite"
      className={cn(
        "fixed inset-0 z-[100] flex items-center justify-center overflow-hidden bg-background p-6",
        "duration-300 animate-in fade-in",
        finishing && "pointer-events-none transition-opacity delay-500 duration-400 opacity-0"
      )}
    >
      {/* Mesmo fundo da tela de login, para a transição parecer natural */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute -left-24 -top-24 h-72 w-72 rounded-full bg-primary/20 blur-3xl motion-safe:animate-float" />
        <div className="absolute -bottom-32 right-[-6rem] h-96 w-96 rounded-full bg-primary/10 blur-3xl motion-safe:animate-float-slow" />
      </div>
      <div className="bg-grid pointer-events-none absolute inset-0 opacity-[0.3] [mask-image:radial-gradient(ellipse_at_center,black,transparent_70%)]" />

      {phase === "failed" ? (
        <FailedCard />
      ) : (
        <div className="relative w-full max-w-sm text-center">
          {/* Logo com anéis pulsando */}
          <div className="relative mx-auto mb-8 flex h-20 w-20 items-center justify-center">
            {!finishing && (
              <>
                <span className="absolute inset-0 rounded-3xl bg-primary/30 motion-safe:animate-ping [animation-duration:2.2s]" />
                <span className="absolute -inset-3 rounded-[28px] border border-primary/20 motion-safe:animate-pulse" />
              </>
            )}
            <div className="relative flex h-20 w-20 items-center justify-center rounded-3xl bg-primary shadow-xl shadow-primary/40">
              {finishing ? (
                <Check className="h-9 w-9 text-primary-foreground duration-300 animate-in zoom-in-50" />
              ) : (
                <CalendarDays className="h-9 w-9 text-primary-foreground" />
              )}
            </div>
          </div>

          <h1 className="text-xl font-semibold text-foreground">
            {finishing ? "Tudo pronto!" : "Preparando o sistema"}
          </h1>
          <p className="mt-2 text-sm text-muted-foreground">
            {finishing
              ? "Abrindo o painel…"
              : "O servidor estava em repouso por falta de uso e está ligando de novo. Isso leva até 1 minuto — não precisa recarregar a página."}
          </p>

          {/* Barra de progresso */}
          <div className="mt-8 h-1.5 w-full overflow-hidden rounded-full bg-muted">
            <div
              className="h-full rounded-full bg-gradient-to-r from-primary/70 to-primary transition-[width] duration-700 ease-out"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="mt-2 text-right font-mono text-xs tabular-nums text-muted-foreground">
            {finishing ? "concluído" : `${elapsed}s`}
          </p>

          {/* Etapas reais */}
          <ol className="mt-6 space-y-2 text-left">
            {STEPS.map((step, index) => {
              const active = stepIndex(current) === index && !finishing;
              const done = stepIndex(current) > index || finishing;
              const Icon = step.icon;
              return (
                <li
                  key={step.key}
                  className={cn(
                    "flex items-center gap-3 rounded-lg border px-3 py-2.5 text-sm transition-colors duration-300",
                    active && "border-primary/40 bg-primary/10 text-foreground",
                    done && "border-success/20 bg-success/5 text-foreground/80",
                    !active && !done && "border-border/60 text-muted-foreground/60"
                  )}
                >
                  <span
                    className={cn(
                      "flex h-7 w-7 shrink-0 items-center justify-center rounded-md",
                      active && "bg-primary/15 text-primary",
                      done && "bg-success/15 text-success",
                      !active && !done && "bg-muted text-muted-foreground/60"
                    )}
                  >
                    {done ? (
                      <Check className="h-4 w-4" />
                    ) : active ? (
                      <Loader2 className="h-4 w-4 motion-safe:animate-spin" />
                    ) : (
                      <Icon className="h-4 w-4" />
                    )}
                  </span>
                  {step.label}
                </li>
              );
            })}
          </ol>

          {elapsed >= 75 && !finishing && (
            <p className="mt-5 text-xs text-muted-foreground duration-300 animate-in fade-in">
              Está demorando mais que o normal, mas ainda estamos tentando…
            </p>
          )}
        </div>
      )}
    </div>
  );
}

function FailedCard() {
  return (
    <div className="relative w-full max-w-sm rounded-2xl border border-border bg-card/80 p-8 text-center shadow-2xl backdrop-blur-xl duration-300 animate-in fade-in zoom-in-95">
      <div className="mx-auto mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-destructive/10 text-destructive">
        <AlertTriangle className="h-7 w-7" />
      </div>
      <h1 className="text-lg font-semibold text-foreground">O servidor não respondeu</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        Esperamos 2 minutos e ele não ligou. Confira sua internet e tente de novo. Se continuar,
        avise o responsável pelo sistema — o servidor pode estar pausado.
      </p>
      <Button onClick={retryServer} className="mt-6 w-full">
        <RefreshCw className="mr-2 h-4 w-4" />
        Tentar novamente
      </Button>
    </div>
  );
}
