import { useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import { AlertTriangle, CalendarDays, Check, CheckCircle2, Loader2, X } from "lucide-react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { api } from "@/services/api";
import type { PublicAvailability } from "@/types/public";

const WEEKDAYS = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"];

/** Página aberta pelo integrante (sem login) para marcar os dias em que pode servir. */
export function PublicAvailabilityPage() {
  const { token = "" } = useParams();
  const [data, setData] = useState<PublicAvailability | null>(null);
  const [values, setValues] = useState<Record<number, boolean>>({});
  const [loadError, setLoadError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [savedAt, setSavedAt] = useState<Date | null>(null);

  useEffect(() => {
    let alive = true;
    api
      .getPublicAvailability(token)
      .then((result) => {
        if (!alive) return;
        setData(result);
        setValues(Object.fromEntries(result.slots.map((s) => [s.id, s.is_available])));
      })
      .catch((err) => alive && setLoadError(err instanceof Error ? err.message : "Link inválido"));
    return () => {
      alive = false;
    };
  }, [token]);

  const changed = useMemo(
    () => !!data && data.slots.some((s) => values[s.id] !== s.is_available),
    [data, values]
  );
  const count = Object.values(values).filter(Boolean).length;

  function toggle(id: number) {
    setValues((current) => ({ ...current, [id]: !current[id] }));
    setSavedAt(null);
    setSaveError(null);
  }

  async function save() {
    if (!data) return;
    setSaving(true);
    setSaveError(null);
    try {
      const items = data.slots.map((s) => ({ slot_id: s.id, is_available: !!values[s.id] }));
      await api.savePublicAvailability(token, items);
      setData({ ...data, slots: data.slots.map((s) => ({ ...s, is_available: !!values[s.id] })) });
      setSavedAt(new Date());
    } catch (err) {
      setSaveError(err instanceof Error ? err.message : "Não foi possível salvar");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="relative min-h-dvh overflow-hidden bg-background px-4 py-8 sm:py-14">
      <div className="pointer-events-none absolute -left-24 -top-24 h-72 w-72 rounded-full bg-primary/20 blur-3xl" />
      <div className="relative mx-auto w-full max-w-md">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary shadow-lg shadow-primary/30">
            <CalendarDays className="h-6 w-6 text-primary-foreground" />
          </div>
          <div>
            <p className="text-sm font-semibold text-foreground">Escala</p>
            <p className="text-xs text-muted-foreground">{data?.team_label ?? "Disponibilidade"}</p>
          </div>
        </div>

        {loadError ? (
          <div className="rounded-2xl border border-border bg-card p-6 text-center">
            <AlertTriangle className="mx-auto h-8 w-8 text-warning" />
            <h1 className="mt-3 text-lg font-semibold text-foreground">Não foi possível abrir</h1>
            <p className="mt-2 text-sm text-muted-foreground">{loadError}</p>
          </div>
        ) : !data ? (
          <div className="flex items-center justify-center gap-2 py-20 text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin" />
            Carregando…
          </div>
        ) : (
          <div className="duration-300 animate-in fade-in">
            <h1 className="text-2xl font-bold text-foreground">Olá, {data.member_name.split(" ")[0]}!</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Toque nos dias em que você <strong className="text-foreground">pode servir</strong> na escala
              da {data.ministry_label} e depois em salvar. Vale para todas as semanas, até você mudar.
            </p>

            {data.slots.length === 0 ? (
              <p className="mt-6 rounded-xl border border-dashed border-border p-6 text-center text-sm text-muted-foreground">
                A equipe ainda não cadastrou os dias da escala.
              </p>
            ) : (
              <ul className="mt-6 space-y-2.5">
                {data.slots.map((slot) => {
                  const on = !!values[slot.id];
                  return (
                    <li key={slot.id}>
                      <button
                        type="button"
                        role="switch"
                        aria-checked={on}
                        onClick={() => toggle(slot.id)}
                        className={cn(
                          "flex w-full items-center gap-3 rounded-xl border px-4 py-4 text-left transition-colors",
                          on
                            ? "border-success/40 bg-success/10"
                            : "border-border bg-card [@media(hover:hover)]:hover:border-foreground/20"
                        )}
                      >
                        <span
                          className={cn(
                            "flex h-8 w-8 shrink-0 items-center justify-center rounded-full",
                            on ? "bg-success text-white" : "bg-muted text-muted-foreground"
                          )}
                        >
                          {on ? <Check className="h-4 w-4" /> : <X className="h-4 w-4" />}
                        </span>
                        <span className="min-w-0 flex-1">
                          <span className="block truncate font-medium text-foreground">{slot.label}</span>
                          {slot.day_of_week !== null && WEEKDAYS[slot.day_of_week] !== slot.label && (
                            <span className="block text-xs text-muted-foreground">{WEEKDAYS[slot.day_of_week]}</span>
                          )}
                        </span>
                        <span className={cn("text-xs font-medium", on ? "text-success" : "text-muted-foreground")}>
                          {on ? "Posso" : "Não posso"}
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}

            {saveError && (
              <p role="alert" className="mt-4 rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
                {saveError}
              </p>
            )}

            {data.slots.length > 0 && (
              <div className="sticky bottom-4 mt-6">
                {savedAt && !changed ? (
                  <div role="status" className="flex items-center justify-center gap-2 rounded-xl border border-success/30 bg-success/10 px-4 py-3 text-sm font-medium text-success duration-300 animate-in fade-in">
                    <CheckCircle2 className="h-4 w-4" />
                    Salvo! Obrigado. Pode fechar esta página.
                  </div>
                ) : (
                  <Button onClick={save} disabled={saving || !changed} className="h-12 w-full text-base shadow-lg shadow-primary/25">
                    {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                    {changed ? `Salvar (${count} ${count === 1 ? "dia" : "dias"})` : "Nada para salvar"}
                  </Button>
                )}
              </div>
            )}

            {data.updated_at && !savedAt && (
              <p className="mt-4 text-center text-xs text-muted-foreground">
                Última atualização: {new Date(data.updated_at).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" })}
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
