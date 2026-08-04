const TOKEN_KEY = "escala_token";
const MINISTRY_KEY = "escala_ministry";
const MINISTRY_LABEL_KEY = "escala_ministry_label";

export interface Session {
  ministry: string;
  ministryLabel: string;
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(MINISTRY_KEY);
  localStorage.removeItem(MINISTRY_LABEL_KEY);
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
