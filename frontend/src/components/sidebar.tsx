import { useEffect, useRef, useState, type TouchEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Users,
  Briefcase,
  Calendar,
  CalendarDays,
  CalendarPlus,
  Edit3,
  History,
  MessageCircle,
  Menu,
  LogOut,
  UserCog,
} from "lucide-react";

import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { clearToken, getMinistry, getUserName } from "@/lib/auth";

const navigation = [
  { name: "Dashboard", href: "/", icon: LayoutDashboard },
  { name: "Integrantes", href: "/integrantes", icon: Users },
  { name: "Funções", href: "/funcoes", icon: Briefcase },
  { name: "Dias da Escala", href: "/dias", icon: CalendarDays },
  { name: "Disponibilidade", href: "/disponibilidade", icon: Calendar },
  { name: "Gerar Escala", href: "/escala/gerar", icon: CalendarPlus },
  { name: "Editar Escala", href: "/escala/editar", icon: Edit3 },
  { name: "Histórico", href: "/historico", icon: History },
  { name: "WhatsApp", href: "/whatsapp", icon: MessageCircle },
  { name: "Usuários", href: "/usuarios", icon: UserCog },
];

export function Sidebar() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const [isOpen, setIsOpen] = useState(false);
  // Arrasto do menu no celular: quanto o dedo já puxou para a esquerda (px, <= 0).
  const [dragX, setDragX] = useState(0);
  const dragStart = useRef<{ x: number; y: number; horizontal: boolean | null } | null>(null);

  // Menu aberto no celular: trava a rolagem da página por trás e fecha com Esc.
  useEffect(() => {
    if (!isOpen) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && setIsOpen(false);
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = previous;
      window.removeEventListener("keydown", onKey);
    };
  }, [isOpen]);

  function handleTouchStart(event: TouchEvent) {
    if (!isOpen) return;
    const touch = event.touches[0];
    dragStart.current = { x: touch.clientX, y: touch.clientY, horizontal: null };
  }

  function handleTouchMove(event: TouchEvent) {
    const start = dragStart.current;
    if (!start) return;
    const touch = event.touches[0];
    const dx = touch.clientX - start.x;
    const dy = touch.clientY - start.y;
    // Decide no começo se o gesto é de arrastar o menu ou de rolar a lista.
    if (start.horizontal === null && Math.abs(dx) + Math.abs(dy) > 8) {
      start.horizontal = Math.abs(dx) > Math.abs(dy);
    }
    if (start.horizontal) setDragX(Math.min(0, dx));
  }

  function handleTouchEnd() {
    if (dragStart.current?.horizontal && dragX < -60) setIsOpen(false);
    dragStart.current = null;
    setDragX(0);
  }
  const { ministryLabel } = getMinistry();
  const userName = getUserName();

  function handleLogout() {
    clearToken();
    navigate("/login", { replace: true });
  }

  return (
    <>
      {!isOpen && (
        <Button
          variant="ghost"
          size="icon"
          className="fixed top-4 left-4 z-50 lg:hidden"
          onClick={() => setIsOpen(true)}
          aria-label="Abrir menu"
        >
          <Menu className="h-5 w-5" />
        </Button>
      )}

      {isOpen && (
        <div
          className="fixed inset-0 bg-background/80 backdrop-blur-sm z-40 lg:hidden"
          onClick={() => setIsOpen(false)}
        />
      )}

      <aside
        className={cn(
          "fixed left-0 top-0 z-40 h-dvh w-64 border-r border-sidebar-border bg-sidebar lg:translate-x-0",
          dragX === 0 && "transition-transform duration-300",
          isOpen ? "translate-x-0" : "-translate-x-full"
        )}
        style={dragX ? { transform: `translateX(${dragX}px)` } : undefined}
        onTouchStart={handleTouchStart}
        onTouchMove={handleTouchMove}
        onTouchEnd={handleTouchEnd}
        onTouchCancel={handleTouchEnd}
      >
        {/* Puxador (só no celular): arraste para a esquerda ou toque para fechar. */}
        <button
          type="button"
          onClick={() => setIsOpen(false)}
          aria-label="Fechar menu"
          className={cn(
            "absolute -right-6 top-1/2 flex h-24 w-6 -translate-y-1/2 items-center justify-center rounded-r-xl border border-l-0 border-sidebar-border bg-sidebar lg:hidden",
            !isOpen && "hidden"
          )}
        >
          <span className="h-10 w-1 rounded-full bg-muted-foreground/50" />
        </button>

        <div className="flex h-full flex-col">
          <div className="flex h-16 items-center gap-3 border-b border-sidebar-border px-6">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary">
              <Calendar className="h-5 w-5 text-primary-foreground" />
            </div>
            <div>
              <h1 className="text-sm font-semibold text-sidebar-foreground">
                Escala {ministryLabel}
              </h1>
              <p className="text-xs text-muted-foreground">Sistema de Gestão</p>
            </div>
          </div>

          <nav className="flex-1 space-y-1 p-4">
            {navigation.map((item) => {
              const isActive = pathname === item.href ||
                (item.href !== "/" && pathname.startsWith(item.href));

              return (
                <Link
                  key={item.name}
                  to={item.href}
                  onClick={() => setIsOpen(false)}
                  className={cn(
                    "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                    isActive
                      ? "bg-sidebar-accent text-primary"
                      : "text-sidebar-foreground/70 hover:bg-sidebar-accent/50 hover:text-sidebar-foreground"
                  )}
                >
                  <item.icon className={cn("h-4 w-4", isActive && "text-primary")} />
                  {item.name}
                </Link>
              );
            })}
          </nav>

          <div className="space-y-3 border-t border-sidebar-border p-4">
            <Button
              variant="ghost"
              className="w-full justify-start gap-3 text-sidebar-foreground/70 hover:text-sidebar-foreground"
              onClick={handleLogout}
            >
              <LogOut className="h-4 w-4" />
              Sair
            </Button>
            <div className="rounded-lg bg-sidebar-accent/50 px-4 py-3">
              <p className="truncate text-xs font-medium text-sidebar-foreground">
                {userName || "Versão 1.0"}
              </p>
              <p className="text-xs text-muted-foreground/70">Equipe de {ministryLabel}</p>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
