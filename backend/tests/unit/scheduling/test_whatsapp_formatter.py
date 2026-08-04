from datetime import date

from app.domain.whatsapp.formatter import format_whatsapp_message
from app.domain.whatsapp.types import WhatsappItem


def test_format_whatsapp_message():
    items = [
        WhatsappItem(
            slot_code="WEDNESDAY",
            slot_label="Culto de Quarta",
            role_name="Sonoplasta",
            member_name="Ana",
            slot_day_of_week=2,
        ),
        WhatsappItem(
            slot_code="SUNDAY_SECOND_SERVICE",
            slot_label="2º Culto",
            role_name="Videomaker",
            member_name=None,
            slot_order=1,
            slot_day_of_week=6,
        ),
    ]

    message = format_whatsapp_message(date(2026, 3, 9), items)

    assert "*A paz do Senhor!*" in message
    assert "Equipe de Mídia" in message
    assert "Período:* 09/03 a 15/03/2026" in message
    # Cabeçalho do dia usa a data real calculada a partir do início da semana.
    assert "📅 *Quarta-feira — 11/03*" in message
    assert "_Culto de Quarta_" in message
    assert "*Sonoplasta:* Ana" in message
    assert "*Videomaker:* ⚠️ A definir" in message
    # Não deve mais informar a quantidade de vagas em aberto.
    assert "a definir." not in message
    assert "vaga" not in message


def test_format_uses_the_team_label_of_the_ministry():
    items = [
        WhatsappItem(
            slot_code="WEDNESDAY",
            slot_label="Culto de Quarta",
            role_name="Baterista",
            member_name="Pedro",
            slot_day_of_week=2,
        ),
    ]

    message = format_whatsapp_message(date(2026, 3, 9), items, team_label="Equipe de Louvor")

    assert "Escala da Equipe de Louvor" in message
    assert "Mídia" not in message
    assert "*Baterista:* Pedro" in message


def test_format_without_weekday_falls_back_to_label():
    items = [
        WhatsappItem(
            slot_code="X",
            slot_label="Evento Especial",
            role_name="Fotógrafo",
            member_name="João",
        ),
    ]

    message = format_whatsapp_message(date(2026, 3, 9), items)

    assert "📅 *Evento Especial*" in message
    assert "*Fotógrafo:* João" in message
