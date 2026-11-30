export interface SlotRoleRef {
  id: number;
  name: string;
  /** Quantas pessoas essa função precisa neste dia. */
  quantity: number;
}

export interface Slot {
  id: number;
  code: string;
  label: string;
  day_of_week: number | null;
  order: number;
  is_active: boolean;
  roles: SlotRoleRef[];
}

export interface SlotRoleInput {
  role_id: number;
  quantity: number;
}

export interface SlotPayload {
  label: string;
  day_of_week: number | null;
  order: number;
  is_active: boolean;
  roles: SlotRoleInput[];
}

export type SlotDeleteResult = {
  deleted: boolean;
  // true quando o dia já tinha sido usado em escalas e foi só desativado.
  deactivated: boolean;
};
