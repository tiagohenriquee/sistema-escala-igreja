export type User = {
  id: number;
  username: string;
  name: string;
  is_active: boolean;
  last_login_at?: string | null;
  created_at?: string | null;
};

export type UserCreate = {
  username: string;
  name: string;
  password: string;
};

export type UserUpdate = {
  name?: string;
  is_active?: boolean;
  password?: string;
};
