import { ComponentType, lazy, ReactNode, Suspense } from "react";
import { createBrowserRouter, Navigate } from "react-router-dom";
import { Loader2 } from "lucide-react";

import { LoginPage } from "../features/auth/LoginPage";
import { ProtectedRoute } from "../components/protected-route";

/**
 * Cada tela vira um arquivo separado, baixado só quando é aberta — o login (primeira
 * tela) carrega bem mais leve, o que faz diferença no celular.
 */
function page<K extends string>(load: () => Promise<{ [key in K]: ComponentType }>, name: K) {
  const Component = lazy(async (): Promise<{ default: ComponentType }> => ({ default: (await load())[name] }));
  return (
    <Suspense fallback={<PageLoading />}>
      <Component />
    </Suspense>
  );
}

function PageLoading() {
  return (
    <div className="flex min-h-dvh items-center justify-center bg-background text-muted-foreground">
      <Loader2 className="h-5 w-5 animate-spin" aria-label="Carregando" />
    </div>
  );
}

const guarded = (element: ReactNode) => <ProtectedRoute>{element}</ProtectedRoute>;

export const router = createBrowserRouter(
  [
    { path: "/login", element: <LoginPage /> },
    // Link pessoal do integrante — sem login.
    { path: "/d/:token", element: page(() => import("../features/public/PublicAvailabilityPage"), "PublicAvailabilityPage") },
    { path: "/", element: guarded(page(() => import("../features/dashboard/DashboardPage"), "DashboardPage")) },
    { path: "/integrantes", element: guarded(page(() => import("../features/members/MembersPage"), "MembersPage")) },
    { path: "/funcoes", element: guarded(page(() => import("../features/roles/RolesPage"), "RolesPage")) },
    { path: "/dias", element: guarded(page(() => import("../features/slots/SlotsPage"), "SlotsPage")) },
    {
      path: "/disponibilidade",
      element: guarded(page(() => import("../features/availability/AvailabilityPage"), "AvailabilityPage")),
    },
    {
      path: "/escala/gerar",
      element: guarded(page(() => import("../features/schedules/GenerateSchedulePage"), "GenerateSchedulePage")),
    },
    {
      path: "/escala/editar",
      element: guarded(page(() => import("../features/schedules/EditSchedulePage"), "EditSchedulePage")),
    },
    {
      path: "/whatsapp",
      element: guarded(page(() => import("../features/schedules/WhatsappPreviewPage"), "WhatsappPreviewPage")),
    },
    { path: "/historico", element: guarded(page(() => import("../features/history/HistoryPage"), "HistoryPage")) },
    { path: "/usuarios", element: guarded(page(() => import("../features/users/UsersPage"), "UsersPage")) },
    { path: "/gerar-escala", element: <Navigate to="/escala/gerar" replace /> },
    { path: "/editar-escala", element: <Navigate to="/escala/editar" replace /> },
    { path: "/mensagem", element: <Navigate to="/whatsapp" replace /> },
    { path: "*", element: <Navigate to="/" replace /> },
  ],
);
