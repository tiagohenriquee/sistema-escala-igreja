import { API_BASE_URL } from "@/lib/api-url";

/**
 * Acompanha se a API está acordada.
 *
 * No plano gratuito do Render a API "dorme" depois de um tempo sem uso, e o banco
 * (Neon) também. O primeiro acesso depois disso pode levar até ~1 minuto. Em vez de
 * deixar a pessoa olhando um botão girando, a tela de carregamento acompanha as
 * etapas reais: primeiro o servidor responde (/health), depois o banco (/health/ready).
 */
export type ServerPhase =
  | "idle" // tudo certo (ou ainda verificando rápido — nada na tela)
  | "server" // aguardando o servidor iniciar
  | "database" // servidor de pé, aguardando o banco de dados
  | "failed"; // desistimos depois de muito tempo

export interface ServerState {
  phase: ServerPhase;
  /** Quando começou a espera (para mostrar o tempo decorrido). */
  startedAt: number | null;
  /**
   * Aumenta cada vez que a API volta depois de a tela de espera ter aparecido.
   * O app usa isso para recarregar as telas, cujas requisições falharam enquanto esperava.
   */
  generation: number;
}

/** Só mostra a tela se a API demorar mais que isso (evita piscar quando está acordada). */
const SHOW_AFTER_MS = 1500;
/** Depois disso, mostra o erro com botão de tentar de novo. */
const GIVE_UP_MS = 120_000;
const ATTEMPT_TIMEOUT_MS = 20_000;
const RETRY_DELAY_MS = 2_000;

let state: ServerState = { phase: "idle", startedAt: null, generation: 0 };
const listeners = new Set<() => void>();

function setState(next: Omit<ServerState, "generation"> & { generation?: number }) {
  state = { generation: state.generation, ...next };
  listeners.forEach((listener) => listener());
}

export const serverStatus = {
  subscribe(listener: () => void) {
    listeners.add(listener);
    return () => {
      listeners.delete(listener);
    };
  },
  get: () => state,
};

const sleep = (ms: number) => new Promise((resolve) => window.setTimeout(resolve, ms));

async function ping(path: string): Promise<boolean> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), ATTEMPT_TIMEOUT_MS);
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      cache: "no-store",
      signal: controller.signal,
    });
    return response.ok;
  } catch {
    return false;
  } finally {
    window.clearTimeout(timer);
  }
}

let inFlight: Promise<boolean> | null = null;
/** Houve erro mostrado na tela (ex.: "Tentar novamente") — recarrega as telas ao voltar. */
let hadFailure = false;

/**
 * Garante que a API (e o banco) estão respondendo. Chamadas simultâneas
 * compartilham a mesma verificação. Resolve `true` quando está tudo pronto.
 */
export function ensureServerAwake(): Promise<boolean> {
  if (inFlight) return inFlight;

  inFlight = (async () => {
    const startedAt = Date.now();
    let step: "server" | "database" = "server";
    const showTimer = window.setTimeout(() => setState({ phase: step, startedAt }), SHOW_AFTER_MS);
    const visible = () => state.phase !== "idle";

    try {
      for (const [path, current] of [
        ["/health", "server"],
        ["/health/ready", "database"],
      ] as const) {
        step = current;
        if (visible()) setState({ phase: step, startedAt });
        while (!(await ping(path))) {
          if (Date.now() - startedAt > GIVE_UP_MS) {
            setState({ phase: "failed", startedAt });
            return false;
          }
          await sleep(RETRY_DELAY_MS);
        }
      }
      const recovered = visible() || hadFailure;
      hadFailure = false;
      setState({
        phase: "idle",
        startedAt: null,
        generation: recovered ? state.generation + 1 : state.generation,
      });
      return true;
    } finally {
      window.clearTimeout(showTimer);
      inFlight = null;
    }
  })();

  return inFlight;
}

/** Botão "Tentar novamente" da tela de erro. */
export function retryServer() {
  hadFailure = true;
  setState({ phase: "idle", startedAt: null });
  void ensureServerAwake();
}
