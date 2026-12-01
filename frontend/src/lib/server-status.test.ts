import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

type Status = typeof import("./server-status");

/** Cada teste usa um módulo novo (o estado é global no módulo). */
async function freshModule(): Promise<Status> {
  vi.resetModules();
  return import("./server-status");
}

function respond(ok: boolean) {
  return Promise.resolve(new Response(null, { status: ok ? 200 : 503 }));
}

describe("ensureServerAwake", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("API acordada: não mostra a tela nem recarrega as telas", async () => {
    vi.stubGlobal("fetch", vi.fn(() => respond(true)));
    const { ensureServerAwake, serverStatus } = await freshModule();
    const phases: string[] = [];
    serverStatus.subscribe(() => phases.push(serverStatus.get().phase));

    await expect(ensureServerAwake()).resolves.toBe(true);
    expect(phases.every((p) => p === "idle")).toBe(true);
    expect(serverStatus.get().generation).toBe(0);
  });

  it("API dormindo: mostra servidor → banco → some e recarrega as telas", async () => {
    // /health falha 2x, depois responde; /health/ready falha 1x, depois responde.
    const answers: Record<string, boolean[]> = { "/health": [false, false, true], "/health/ready": [false, true] };
    vi.stubGlobal(
      "fetch",
      vi.fn((url: string) => {
        const path = new URL(url).pathname;
        return respond(answers[path].shift() ?? true);
      })
    );
    const { ensureServerAwake, serverStatus } = await freshModule();
    const phases: string[] = [];
    serverStatus.subscribe(() => {
      const { phase } = serverStatus.get();
      if (phases[phases.length - 1] !== phase) phases.push(phase);
    });

    const done = ensureServerAwake();
    await vi.advanceTimersByTimeAsync(10_000);
    await expect(done).resolves.toBe(true);
    expect(phases).toEqual(["server", "database", "idle"]);
    expect(serverStatus.get().generation).toBe(1);
  });

  it("chamadas simultâneas compartilham a mesma verificação", async () => {
    const fetchMock = vi.fn(() => respond(true));
    vi.stubGlobal("fetch", fetchMock);
    const { ensureServerAwake } = await freshModule();
    await Promise.all([ensureServerAwake(), ensureServerAwake(), ensureServerAwake()]);
    expect(fetchMock).toHaveBeenCalledTimes(2); // /health + /health/ready, uma vez só
  });

  it("desiste depois de 2 minutos e mostra o erro", async () => {
    vi.stubGlobal("fetch", vi.fn(() => respond(false)));
    const { ensureServerAwake, serverStatus } = await freshModule();
    const done = ensureServerAwake();
    await vi.advanceTimersByTimeAsync(125_000);
    await expect(done).resolves.toBe(false);
    expect(serverStatus.get().phase).toBe("failed");
  });
});
