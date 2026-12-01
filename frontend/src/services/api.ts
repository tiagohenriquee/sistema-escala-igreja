import { API_BASE_URL } from "@/lib/api-url";
import { ensureServerAwake } from "@/lib/server-status";
import type { PublicAvailability } from "@/types/public";
import type {
  Availability,
  AvailabilityUpsert,
  Member,
  Role,
  Schedule,
  ScheduleItemInput,
  ScheduleSummary,
  Slot,
  SlotDeleteResult,
  SlotPayload,
  User,
  UserCreate,
  UserUpdate,
  WhatsappPreview,
} from "../types";
import { clearToken, getToken, setMinistry, setToken, setUserName } from "../lib/auth";

type TokenResponse = {
  access_token: string;
  ministry: string;
  ministry_label: string;
  name: string;
};

function storeSession(data: TokenResponse): void {
  setToken(data.access_token);
  setMinistry(data.ministry, data.ministry_label);
  setUserName(data.name);
}


/** Erros do FastAPI vêm como {"detail": "..."} — mostra a mensagem, não o JSON cru. */
async function readErrorMessage(response: Response): Promise<string> {
  const body = await response.text();
  if (!body) return "Erro ao comunicar com a API";
  try {
    const { detail } = JSON.parse(body) as { detail?: unknown };
    if (typeof detail === "string") return detail;
  } catch {
    // Corpo não é JSON — cai no texto bruto abaixo.
  }
  return body;
}

/** fetch com mensagem amigável quando o servidor não responde (ex.: API acordando). */
async function send(url: string, init: RequestInit): Promise<Response> {
  // Se a resposta demorar, pode ser a API acordando: a tela de carregamento verifica
  // e só aparece de fato se o servidor não responder rápido.
  const slowTimer = window.setTimeout(() => void ensureServerAwake(), SLOW_REQUEST_MS);
  try {
    return await fetch(url, init);
  } catch {
    void ensureServerAwake();
    throw new Error(
      "Não foi possível conectar ao servidor. Verifique sua internet e tente novamente em instantes."
    );
  } finally {
    window.clearTimeout(slowTimer);
  }
}

const SLOW_REQUEST_MS = 4000;

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = getToken();
  const response = await send(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options?.headers ?? {}),
    },
  });

  if (response.status === 401) {
    clearToken();
    if (window.location.pathname !== "/login") {
      window.location.assign("/login");
    }
    throw new Error("Sessão expirada. Faça login novamente.");
  }

  if (!response.ok) {
    throw new Error(await readErrorMessage(response));
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

/** Rotas públicas (link do integrante): sem token, e 401 não manda para o login. */
async function publicRequest<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await send(`${API_BASE_URL}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json" },
  });
  if (!response.ok) throw new Error(await readErrorMessage(response));
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  login: async (username: string, password: string) => {
    const response = await send(`${API_BASE_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: username.trim(), password }),
    });
    if (response.status === 401) {
      throw new Error("Usuário ou senha incorretos");
    }
    if (response.status === 422) {
      throw new Error("Preencha usuário e senha");
    }
    if (!response.ok) {
      // 429 (muitas tentativas) e demais erros já vêm com mensagem em português.
      throw new Error(await readErrorMessage(response));
    }
    const data = (await response.json()) as TokenResponse;
    storeSession(data);
    return data.access_token;
  },

  /** Acorda a API (no Render free ela dorme quando ninguém usa). Nunca lança erro. */
  changePassword: async (currentPassword: string, newPassword: string) => {
    const data = await request<TokenResponse>("/auth/change-password", {
      method: "POST",
      body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
    });
    // O token antigo foi revogado — passa a usar o novo.
    storeSession(data);
  },
  me: () =>
    request<{ user_id: number; username: string; name: string; ministry: string; ministry_label: string; expires_at: number }>(
      "/auth/me"
    ),
  logoutAll: () => request<void>("/auth/logout-all", { method: "POST" }),

  listUsers: () => request<User[]>("/users"),
  createUser: (payload: UserCreate) =>
    request<User>("/users", { method: "POST", body: JSON.stringify(payload) }),
  updateUser: (id: number, payload: UserUpdate) =>
    request<User>(`/users/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),

  listMembers: () => request<Member[]>("/members"),
  createMember: (payload: Partial<Member>) =>
    request<Member>("/members", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateMember: (id: number, payload: Partial<Member>) =>
    request<Member>(`/members/${id}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  setMemberActive: (id: number, isActive: boolean) =>
    request<Member>(`/members/${id}/active?is_active=${isActive}`, {
      method: "PATCH",
    }),
  replaceMemberRoles: (id: number, roleIds: number[]) =>
    request<void>(`/members/${id}/roles`, {
      method: "PUT",
      body: JSON.stringify(roleIds),
    }),

  createAvailabilityLink: (memberId: number) =>
    request<{ token: string }>(`/members/${memberId}/availability-link`, { method: "POST" }),
  createMissingAvailabilityLinks: () =>
    request<{ member_id: number; token: string }[]>("/members/availability-links", { method: "POST" }),
  markAvailabilityRequested: (memberId: number) =>
    request<Member>(`/members/${memberId}/availability-link/requested`, { method: "POST" }),
  revokeAvailabilityLink: (memberId: number) =>
    request<void>(`/members/${memberId}/availability-link`, { method: "DELETE" }),

  // Link pessoal do integrante (sem login).
  getPublicAvailability: (token: string) =>
    publicRequest<PublicAvailability>(`/public/availability/${encodeURIComponent(token)}`),
  savePublicAvailability: (token: string, items: AvailabilityUpsert[]) =>
    publicRequest<void>(`/public/availability/${encodeURIComponent(token)}`, {
      method: "PUT",
      body: JSON.stringify({ items }),
    }),

  listRoles: () => request<Role[]>("/roles"),
  createRole: (payload: Partial<Role>) =>
    request<Role>("/roles", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateRole: (id: number, payload: Partial<Role>) =>
    request<Role>(`/roles/${id}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  listSlots: () => request<Slot[]>("/slots"),
  createSlot: (payload: SlotPayload) =>
    request<Slot>("/slots", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateSlot: (id: number, payload: Partial<SlotPayload>) =>
    request<Slot>(`/slots/${id}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  deleteSlot: (id: number) =>
    request<SlotDeleteResult>(`/slots/${id}`, { method: "DELETE" }),

  listAvailabilities: () => request<Availability[]>("/availabilities"),
  upsertAvailabilities: (memberId: number, items: AvailabilityUpsert[]) =>
    request<void>(`/availabilities/member/${memberId}`, {
      method: "PUT",
      body: JSON.stringify({ items }),
    }),

  generateSchedule: (weekStartDate: string) =>
    request<Schedule>("/schedules/generate", {
      method: "POST",
      body: JSON.stringify({ week_start_date: weekStartDate }),
    }),
  listSchedules: () => request<ScheduleSummary[]>("/schedules"),
  getSchedule: (id: number) => request<Schedule>(`/schedules/${id}`),
  updateSchedule: (id: number, items: ScheduleItemInput[]) =>
    request<Schedule>(`/schedules/${id}`, {
      method: "PUT",
      body: JSON.stringify({ items }),
    }),
  approveSchedule: (id: number) =>
    request<Schedule>(`/schedules/${id}/approve`, { method: "POST" }),
  whatsappPreview: (id: number) =>
    request<WhatsappPreview>(`/schedules/${id}/whatsapp-preview`),
};
