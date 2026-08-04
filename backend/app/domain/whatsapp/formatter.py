from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from app.domain.whatsapp.types import WhatsappItem

UNFILLED_LABEL = "⚠️ A definir"
SEPARATOR = "".join(["━" for _ in range(18)])

WEEKDAY_NAMES = [
    "Segunda-feira",
    "Terça-feira",
    "Quarta-feira",
    "Quinta-feira",
    "Sexta-feira",
    "Sábado",
    "Domingo",
]


def _format_week_range(week_start_date: date) -> str:
    start = week_start_date
    end = week_start_date + timedelta(days=6)
    return f"{start.strftime('%d/%m')} a {end.strftime('%d/%m/%Y')}"


def _slot_date_label(week_start_date: date, day_of_week: int | None, fallback: str) -> str:
    """Cabeçalho do dia: usa a data real quando o dia da semana é conhecido."""
    if day_of_week is None:
        return fallback
    slot_date = week_start_date + timedelta(days=day_of_week)
    weekday_name = WEEKDAY_NAMES[day_of_week % 7]
    return f"{weekday_name} — {slot_date.strftime('%d/%m')}"


def format_whatsapp_message(
    week_start_date: date,
    items: list[WhatsappItem],
    team_label: str = "Equipe de Mídia",
) -> str:
    grouped: dict[str, list[WhatsappItem]] = defaultdict(list)
    slot_meta: dict[str, tuple[int, str, int | None]] = {}
    for item in items:
        grouped[item.slot_code].append(item)
        # Todos os itens de um mesmo slot carregam a mesma ordem/label/dia.
        slot_meta[item.slot_code] = (item.slot_order, item.slot_label, item.slot_day_of_week)

    lines: list[str] = []
    # Cabeçalho
    lines.append("*A paz do Senhor!*")
    lines.append("")
    lines.append(f"Segue a *Escala da {team_label}* para esta semana.")
    lines.append(f"*Período:* {_format_week_range(week_start_date)}")
    lines.append(SEPARATOR)

    ordered_codes = sorted(grouped, key=lambda code: (slot_meta[code][0], slot_meta[code][1]))
    for slot_code in ordered_codes:
        slot_items = grouped[slot_code]
        _, label, day_of_week = slot_meta[slot_code]
        header = _slot_date_label(week_start_date, day_of_week, label)
        lines.append("")
        lines.append(f"📅 *{header}*")
        # Subtítulo com o nome do culto/evento — omitido quando é igual ao
        # cabeçalho (ex.: o dia se chama apenas "Quarta-feira").
        if day_of_week is not None and label != WEEKDAY_NAMES[day_of_week % 7]:
            lines.append(f"_{label}_")
        for item in sorted(slot_items, key=lambda i: (i.role_order, i.role_name)):
            member_name = item.member_name or UNFILLED_LABEL
            lines.append(f"   ▪️ *{item.role_name}:* {member_name}")

    lines.append("")
    lines.append(SEPARATOR)
    lines.append("Qualquer imprevisto, comunicar o líder com antecedência.")
    lines.append("Deus abençoe o serviço de cada um. 🙏")

    return "\n".join(lines)
