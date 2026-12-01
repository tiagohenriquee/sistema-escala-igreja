import { describe, expect, it } from "vitest";

import { availabilityMessage, availabilityUrl, whatsappNumber, whatsappShareUrl } from "./availability-link";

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
