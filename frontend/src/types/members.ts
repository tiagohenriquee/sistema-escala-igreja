export type Member = {
  id: number;
  name: string;
  phone?: string | null;
  is_active: boolean;
  notes?: string | null;
  roles?: { id: number; name: string }[];
  created_at?: string;
  /** Token do link pessoal de disponibilidade (null = sem link). */
  availability_token?: string | null;
  /** Última vez que o integrante salvou pelo link. */
  availability_self_updated_at?: string | null;
  /** Última vez que o responsável enviou/copiou o link pedindo a disponibilidade. */
  availability_requested_at?: string | null;
  updated_at?: string;
};
