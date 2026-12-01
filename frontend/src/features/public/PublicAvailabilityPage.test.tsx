import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { api } from "@/services/api";
import { PublicAvailabilityPage } from "./PublicAvailabilityPage";

function renderAt(token: string) {
  return render(
    <MemoryRouter initialEntries={[`/d/${token}`]}>
      <Routes>
        <Route path="/d/:token" element={<PublicAvailabilityPage />} />
      </Routes>
    </MemoryRouter>
  );
}

describe("PublicAvailabilityPage", () => {
  beforeEach(() => {
    vi.spyOn(api, "getPublicAvailability").mockResolvedValue({
      member_name: "Ana Souza",
      ministry_label: "Mídia",
      team_label: "Equipe de Mídia",
      updated_at: null,
      slots: [
        { id: 1, label: "1º Culto", day_of_week: 6, is_available: true },
        { id: 2, label: "Quarta-feira", day_of_week: 2, is_available: false },
      ],
    });
  });

  it("mostra os dias e salva o que a pessoa marcou", async () => {
    const save = vi.spyOn(api, "savePublicAvailability").mockResolvedValue(undefined);
    renderAt("token-de-teste-123456789");

    expect(await screen.findByText("Olá, Ana!")).toBeInTheDocument();
    const quarta = screen.getByRole("switch", { name: /Quarta-feira/ });
    expect(quarta).toHaveAttribute("aria-checked", "false");
    expect(screen.getByRole("button", { name: "Nada para salvar" })).toBeDisabled();

    await userEvent.click(quarta);
    expect(quarta).toHaveAttribute("aria-checked", "true");
    await userEvent.click(screen.getByRole("button", { name: "Salvar (2 dias)" }));

    expect(save).toHaveBeenCalledWith("token-de-teste-123456789", [
      { slot_id: 1, is_available: true },
      { slot_id: 2, is_available: true },
    ]);
    expect(await screen.findByText(/Salvo! Obrigado/)).toBeInTheDocument();
  });

  it("link inválido mostra a mensagem da API", async () => {
    vi.spyOn(api, "getPublicAvailability").mockRejectedValue(new Error("Link inválido ou desativado."));
    renderAt("qualquer");
    expect(await screen.findByText("Link inválido ou desativado.")).toBeInTheDocument();
  });
});
