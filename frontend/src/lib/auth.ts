const TOKEN_KEY = "escala_token";
const MINISTRY_KEY = "escala_ministry";
const MINISTRY_LABEL_KEY = "escala_ministry_label";
const USER_NAME_KEY = "escala_user_name";

export interface Session {
  ministry: string;
  ministryLabel: string;
}

/** Lê o "exp" (segundos) do JWT sem validar assinatura — só para saber se já venceu. */
function tokenExpiry(token: string): number | null {
  try {
    const payload = token.split(".")[1];
    if (!payload) return null;
    const json = atob(payload.replace(/-/g, "+").replace(/_/g, "/"));
    const { exp } = JSON.parse(json) as { exp?: unknown };
    return typeof exp === "number" ? exp : null;
  } catch {
    return null;
  }
}

function isExpired(token: string): boolean {
  const exp = tokenExpiry(token);
  // Token sem exp legível é tratado como inválido.
  return exp === null || exp * 1000 <= Date.now();
}

export function getToken(): string | null {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token && isExpired(token)) {
    clearToken();
    return null;
  }
  return token;
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(MINISTRY_KEY);
  localStorage.removeItem(MINISTRY_LABEL_KEY);
  localStorage.removeItem(USER_NAME_KEY);
}

export function setUserName(name: string): void {
  localStorage.setItem(USER_NAME_KEY, name);
}

export function getUserName(): string {
  return localStorage.getItem(USER_NAME_KEY) ?? "";
}

export function isAuthenticated(): boolean {
  return getToken() !== null;
}

/** Ministério do usuário logado — define o que ele enxerga e como a tela se identifica. */
export function setMinistry(ministry: string, ministryLabel: string): void {
  localStorage.setItem(MINISTRY_KEY, ministry);
  localStorage.setItem(MINISTRY_LABEL_KEY, ministryLabel);
}

export function getMinistry(): Session {
  return {
    ministry: localStorage.getItem(MINISTRY_KEY) ?? "midia",
    ministryLabel: localStorage.getItem(MINISTRY_LABEL_KEY) ?? "Mídia",
  };
}
