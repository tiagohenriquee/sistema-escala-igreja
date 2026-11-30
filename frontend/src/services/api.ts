import type {
  Availability,
  AvailabilityUpsert,
  Member,
  Role,
  Schedule,
  ScheduleItemInput,
  ScheduleSummary,
  Slot,
  SlotPayload,
  WhatsappPreview,
} from "../types";
import { clearToken, getToken, setMinistry, setToken } from "../lib/auth";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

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
  try {
    return await fetch(url, init);
  } catch {
    throw new Error(
      "Não foi possível conectar ao servidor. Verifique sua internet e tente novamente em instantes."
    );
  }
}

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
    const { access_token, ministry, ministry_label } = (await response.json()) as {
      access_token: string;
      ministry: string;
      ministry_label: string;
    };
    setToken(access_token);
    setMinistry(ministry, ministry_label);
    return access_token;
  },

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
    request<void>(`/slots/${id}`, { method: "DELETE" }),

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
