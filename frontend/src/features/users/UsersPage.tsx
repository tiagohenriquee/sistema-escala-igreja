import { FormEvent, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { KeyRound, Loader2, LogOut, MoreHorizontal, Plus, ShieldCheck, UserCog } from "lucide-react";

import { AppLayout } from "@/components/app-layout";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { clearToken, getMinistry, getUserName } from "@/lib/auth";
import { api } from "@/services/api";
import type { User } from "@/types";

const MIN_PASSWORD = 8;

function formatLastLogin(value?: string | null): string {
  if (!value) return "Nunca entrou";
  return `Último acesso: ${new Date(value).toLocaleString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  })}`;
}

function ErrorBox({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <div
      role="alert"
      className="rounded-lg border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive"
    >
      {message}
    </div>
  );
}

function errorText(err: unknown): string {
  return err instanceof Error ? err.message : "Algo deu errado. Tente novamente.";
}

/** Card "Minha conta": trocar a própria senha e sair de todos os dispositivos. */
function MyAccountCard() {
  const navigate = useNavigate();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSuccess(null);
    if (next.length < MIN_PASSWORD) {
      setError(`A nova senha precisa ter pelo menos ${MIN_PASSWORD} caracteres`);
      return;
    }
    if (next !== confirm) {
      setError("A confirmação não confere com a nova senha");
      return;
    }
    setSaving(true);
    try {
      await api.changePassword(current, next);
      setCurrent("");
      setNext("");
      setConfirm("");
      setSuccess("Senha alterada. As sessões em outros dispositivos foram encerradas.");
    } catch (err) {
      setError(errorText(err));
    } finally {
      setSaving(false);
    }
  }

  async function handleLogoutAll() {
    try {
      await api.logoutAll();
    } finally {
      clearToken();
      navigate("/login", { replace: true });
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <KeyRound className="h-4 w-4 text-primary" />
          Minha conta
        </CardTitle>
        <CardDescription>Logado como {getUserName() || "—"}</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-3">
          <div className="grid gap-2">
            <Label htmlFor="current-password">Senha atual</Label>
            <Input
              id="current-password"
              type="password"
              autoComplete="current-password"
              value={current}
              onChange={(e) => setCurrent(e.target.value)}
              required
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="new-password">Nova senha</Label>
            <Input
              id="new-password"
              type="password"
              autoComplete="new-password"
              value={next}
              onChange={(e) => setNext(e.target.value)}
              placeholder={`Mínimo ${MIN_PASSWORD} caracteres`}
              required
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="confirm-password">Confirmar nova senha</Label>
            <Input
              id="confirm-password"
              type="password"
              autoComplete="new-password"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              required
            />
          </div>
          <div className="space-y-3 sm:col-span-3">
            <ErrorBox message={error} />
            {success && (
              <div
                role="status"
                className="rounded-lg border border-primary/30 bg-primary/10 px-3 py-2 text-sm text-primary"
              >
                {success}
              </div>
            )}
            <div className="flex flex-wrap gap-2">
              <Button type="submit" disabled={saving}>
                {saving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Alterar senha
              </Button>
              <Button type="button" variant="outline" onClick={handleLogoutAll}>
                <LogOut className="mr-2 h-4 w-4" />
                Sair de todos os dispositivos
              </Button>
            </div>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

type DialogMode = { kind: "create" } | { kind: "edit"; user: User } | { kind: "password"; user: User };

export function UsersPage() {
  const { ministryLabel } = getMinistry();
  const [users, setUsers] = useState<User[]>([]);
  const [meId, setMeId] = useState<number | null>(null);
  const [dialog, setDialog] = useState<DialogMode | null>(null);
  const [form, setForm] = useState({ username: "", name: "", password: "" });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pageError, setPageError] = useState<string | null>(null);

  const loadUsers = () => {
    api
      .listUsers()
      .then(setUsers)
      .catch((err) => setPageError(errorText(err)));
  };

  useEffect(() => {
    loadUsers();
    api
      .me()
      .then((session) => setMeId(session.user_id))
      .catch(() => setMeId(null));
  }, []);

  const openDialog = (mode: DialogMode) => {
    setError(null);
    if (mode.kind === "create") setForm({ username: "", name: "", password: "" });
    if (mode.kind === "edit") setForm({ username: mode.user.username, name: mode.user.name, password: "" });
    if (mode.kind === "password") setForm({ username: mode.user.username, name: mode.user.name, password: "" });
    // Abre depois do dropdown fechar, para o foco não brigar com o menu.
    setTimeout(() => setDialog(mode), 0);
  };

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!dialog) return;
    setError(null);
    if (dialog.kind !== "edit" && form.password.length < MIN_PASSWORD) {
      setError(`A senha precisa ter pelo menos ${MIN_PASSWORD} caracteres`);
      return;
    }
    setSaving(true);
    try {
      if (dialog.kind === "create") {
        await api.createUser({ username: form.username, name: form.name, password: form.password });
      } else if (dialog.kind === "edit") {
        await api.updateUser(dialog.user.id, { name: form.name });
      } else {
        await api.updateUser(dialog.user.id, { password: form.password });
      }
      setDialog(null);
      loadUsers();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setSaving(false);
    }
  }

  async function toggleActive(user: User) {
    setPageError(null);
    try {
      await api.updateUser(user.id, { is_active: !user.is_active });
      loadUsers();
    } catch (err) {
      setPageError(errorText(err));
    }
  }

  const title =
    dialog?.kind === "create"
      ? "Novo usuário"
      : dialog?.kind === "edit"
        ? "Editar usuário"
        : `Redefinir senha de ${dialog?.user.name ?? ""}`;

  return (
    <AppLayout
      title="Usuários"
      description={`Quem tem acesso ao painel da equipe de ${ministryLabel.toLowerCase()}`}
      actions={
        <Button onClick={() => openDialog({ kind: "create" })}>
          <Plus className="mr-2 h-4 w-4" />
          Novo Usuário
        </Button>
      }
    >
      <div className="space-y-6">
        <MyAccountCard />

        <ErrorBox message={pageError} />

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {users.map((user) => {
            const isMe = user.id === meId;
            return (
              <Card key={user.id} className={user.is_active ? "" : "opacity-60"}>
                <CardContent className="p-4">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex min-w-0 items-center gap-3">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                        {isMe ? (
                          <ShieldCheck className="h-5 w-5 text-primary" />
                        ) : (
                          <UserCog className="h-5 w-5 text-primary" />
                        )}
                      </div>
                      <div className="min-w-0">
                        <h3 className="truncate font-semibold text-foreground">
                          {user.name}
                          {isMe && <span className="ml-1 text-xs font-normal text-muted-foreground">(você)</span>}
                        </h3>
                        <p className="truncate font-mono text-xs text-muted-foreground">{user.username}</p>
                      </div>
                    </div>
                    <DropdownMenu modal={false}>
                      <DropdownMenuTrigger asChild>
                        <Button variant="ghost" size="icon" className="h-8 w-8" aria-label="Ações">
                          <MoreHorizontal className="h-4 w-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem onSelect={() => openDialog({ kind: "edit", user })}>
                          Editar nome
                        </DropdownMenuItem>
                        {!isMe && (
                          <>
                            <DropdownMenuItem onSelect={() => openDialog({ kind: "password", user })}>
                              Redefinir senha
                            </DropdownMenuItem>
                            <DropdownMenuItem onSelect={() => void toggleActive(user)}>
                              {user.is_active ? "Desativar acesso" : "Reativar acesso"}
                            </DropdownMenuItem>
                          </>
                        )}
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>
                  <div className="mt-3 flex items-center justify-between gap-2">
                    <span className="text-xs text-muted-foreground">{formatLastLogin(user.last_login_at)}</span>
                    {!user.is_active && <Badge variant="secondary">Desativado</Badge>}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </div>

      <Dialog open={dialog !== null} onOpenChange={(open) => !open && setDialog(null)}>
        <DialogContent className="sm:max-w-[420px]">
          <form onSubmit={handleSubmit}>
            <DialogHeader>
              <DialogTitle>{title}</DialogTitle>
              <DialogDescription>
                {dialog?.kind === "create" &&
                  "A pessoa entra com este usuário e senha e vê só os dados desta equipe."}
                {dialog?.kind === "edit" && "O usuário de login não pode ser alterado."}
                {dialog?.kind === "password" &&
                  "A pessoa será desconectada e precisará entrar com a nova senha."}
              </DialogDescription>
            </DialogHeader>
            <div className="grid gap-4 py-4">
              {dialog?.kind !== "password" && (
                <div className="grid gap-2">
                  <Label htmlFor="user-name">Nome</Label>
                  <Input
                    id="user-name"
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    placeholder="Ex: Maria Silva"
                    maxLength={120}
                    required
                  />
                </div>
              )}
              {dialog?.kind === "create" && (
                <div className="grid gap-2">
                  <Label htmlFor="user-username">Usuário (login)</Label>
                  <Input
                    id="user-username"
                    value={form.username}
                    onChange={(e) => setForm({ ...form, username: e.target.value })}
                    placeholder="Ex: maria.silva"
                    autoCapitalize="none"
                    autoCorrect="off"
                    spellCheck={false}
                    pattern="[A-Za-z0-9._\-]{3,}"
                    title="Pelo menos 3 caracteres: letras, números, ponto, hífen ou sublinhado"
                    maxLength={128}
                    required
                  />
                </div>
              )}
              {dialog?.kind !== "edit" && (
                <div className="grid gap-2">
                  <Label htmlFor="user-password">
                    {dialog?.kind === "password" ? "Nova senha" : "Senha inicial"}
                  </Label>
                  <Input
                    id="user-password"
                    type="password"
                    autoComplete="new-password"
                    value={form.password}
                    onChange={(e) => setForm({ ...form, password: e.target.value })}
                    placeholder={`Mínimo ${MIN_PASSWORD} caracteres`}
                    required
                  />
                </div>
              )}
              <ErrorBox message={error} />
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setDialog(null)}>
                Cancelar
              </Button>
              <Button type="submit" disabled={saving}>
                {saving && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Salvar
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </AppLayout>
  );
}
