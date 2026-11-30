import { config } from "./config.js";

export class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/**
 * fetch com timeout, JSON e novas tentativas em falha de rede / 5xx
 * (cobre o Render acordando). 4xx não é repetido.
 */
export async function requestJson(url, { method = "GET", headers = {}, body, retries = config.retries } = {}) {
  let lastError;
  for (let attempt = 1; attempt <= Math.max(1, retries); attempt++) {
    try {
      const res = await fetch(url, {
        method,
        headers: { ...(body !== undefined ? { "Content-Type": "application/json" } : {}), ...headers },
        body: body !== undefined ? JSON.stringify(body) : undefined,
        signal: AbortSignal.timeout(config.requestTimeoutMs),
      });
      const text = await res.text();
      let data = null;
      try {
        data = text ? JSON.parse(text) : null;
      } catch {
        data = text;
      }
      if (!res.ok) {
        const detail = (data && (data.detail || data.message || data.error)) || text || res.statusText;
        const err = new HttpError(res.status, `${method} ${url} → ${res.status}: ${JSON.stringify(detail)}`);
        if (res.status < 500) throw err;
        lastError = err;
      } else {
        return data;
      }
    } catch (err) {
      if (err instanceof HttpError && err.status < 500) throw err;
      lastError = err;
    }
    if (attempt < retries) await sleep(2000 * attempt);
  }
  throw lastError;
}
