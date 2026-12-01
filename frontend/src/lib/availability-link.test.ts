import { describe, expect, it } from "vitest";

import {
  availabilityMessage,
  availabilityRequestStatus,
  availabilityUrl,
  whatsappNumber,
  whatsappShareUrl,
} from "./availability-link";

describe("link de disponibilidade", () => {
  it("monta a URL no mesmo site", () => {
    expect(availabilityUrl("abc", "https://escala.exemplo")).toBe("https://escala.exemplo/d/abc");
  });

  it("normaliza telefones para o WhatsApp", () => {
    expect(whatsappNumber("(11) 98765-4321")).toBe("5511987654321");
    expect(whatsappNumber("011 3456-7890")).toBe("551134567890");
    expect(whatsappNumber("+55 21 99999-0000")).toBe("5521999990000");
    expect(whatsappNumber("1234")).toBeNull();
    expect(whatsappNumber(null)).toBeNull();
  });

  it("abre a conversa com o integrante, ou a escolha de contato sem telefone", () => {
    expect(whatsappShareUrl("11987654321", "oi & tchau")).toBe("https://wa.me/5511987654321?text=oi%20%26%20tchau");
    expect(whatsappShareUrl("", "oi")).toBe("https://wa.me/?text=oi");
  });

  it("mensagem usa o primeiro nome e inclui o link", () => {
    const text = availabilityMessage("  Ana Maria Souza ", "https://x/d/t");
    expect(text).toMatch(/^Olá, Ana!/);
    expect(text).toContain("https://x/d/t");
  });
});

describe("availabilityRequestStatus", () => {
  const base = { availability_token: "tok", availability_requested_at: null, availability_self_updated_at: null };

  it("sem link", () => {
    expect(availabilityRequestStatus({ ...base, availability_token: null })).toBe("no_link");
  });

  it("com link e sem envio", () => {
    expect(availabilityRequestStatus(base)).toBe("not_sent");
  });

  it("enviado e sem resposta depois", () => {
    expect(
      availabilityRequestStatus({
        ...base,
        availability_requested_at: "2026-12-01T10:00:00Z",
        availability_self_updated_at: "2026-11-20T10:00:00Z",
      })
    ).toBe("waiting");
  });

  it("respondeu depois do envio", () => {
    expect(
      availabilityRequestStatus({
        ...base,
        availability_requested_at: "2026-12-01T10:00:00Z",
        availability_self_updated_at: "2026-12-01T12:00:00Z",
      })
    ).toBe("answered");
  });

  it("salvou sem envio registrado conta como respondeu", () => {
    expect(availabilityRequestStatus({ ...base, availability_self_updated_at: "2026-12-01T12:00:00Z" })).toBe(
      "answered"
    );
  });
});
