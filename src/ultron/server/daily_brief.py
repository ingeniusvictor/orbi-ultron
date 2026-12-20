"""On-demand daily briefing. Reads only Gmail headers and a Google Calendar feed."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from urllib.parse import urlsplit

import httpx
import tomllib

from ultron.core.paths import get_config_dir
from ultron.server import brief_google

MAIL_LIMIT = 20
CALENDAR_LIMIT = 5 * 1024 * 1024
_COMMAND = re.compile(
    r"^\W*(?:(?:hola|oye)\s+)?(?:(?:orbi|orby|orbit)[\s,]+)?"
    r"(?:(?:dame|lee|mu[eé]strame)(?:\s+(?:mi|el))?\s+)?"
    r"(?:resumen diario|resumen de hoy|resumen del d[ií]a|"
    r"qu[eé] citas tengo hoy|qu[eé] tengo urgente hoy|mi agenda de hoy)\W*$",
    re.I,
)
_URGENT = re.compile(
    r"\b(?:urgente|urgencia|urgent|asap|today only|[uú]ltimo aviso|final notice|"
    r"vence hoy|plazo (?:vence|termina) hoy|due today|response required today)\b",
    re.I,
)
_ACTION = re.compile(
    r"\b(?:acci[oó]n requerida|pendiente de confirmaci[oó]n|action required)\b", re.I
)


def requested(text: str) -> bool:
    return bool(_COMMAND.fullmatch(text))


def _short(value: object, fallback: str = "", limit: int = 140) -> str:
    return " ".join(str(value or "").split())[:limit] or fallback


def classify_mail(headers: list[dict[str, str]]) -> list[dict[str, str]]:
    """Find urgency indicators in the Gmail metadata received from Google."""
    messages = []
    for msg in headers:
        subject = _short(msg.get("subject"), "(sin asunto)")
        signal = ""
        if _URGENT.search(subject):
            signal = "El asunto indica urgencia o un plazo inmediato"
        elif msg.get("importance", "").strip().lower() == "high" or re.match(
            r"^1\b", msg.get("x-priority", "").strip()
        ):
            signal = "El remitente marcó prioridad alta"
        messages.append(
            {
                "sender": _short(msg.get("from"), "(remitente desconocido)"),
                "subject": subject,
                "signal": signal,
            }
        )
    return messages


def read_calendar(url: str, now: datetime) -> list[dict[str, str]]:
    """Fetch only a Google Calendar iCal feed and expand events for the local day."""
    import icalendar
    import recurring_ical_events

    address = urlsplit(url)
    if (
        address.scheme != "https"
        or address.netloc.lower() != "calendar.google.com"
        or not address.path.startswith("/calendar/ical/")
    ):
        raise ValueError("Expected a Google Calendar iCal URL")
    data = bytearray()
    with httpx.stream("GET", url, timeout=12, follow_redirects=False) as feed:
        feed.raise_for_status()
        for chunk in feed.iter_bytes():
            if len(data) + len(chunk) > CALENDAR_LIMIT:
                raise ValueError("Calendar feed is too large")
            data.extend(chunk)

    calendar = icalendar.Calendar.from_ical(bytes(data))
    day = now.date()
    start = datetime.combine(day, time.min).astimezone()
    end = datetime.combine(day + timedelta(days=1), time.min).astimezone()
    events = []
    for event in recurring_ical_events.of(calendar).between(start, end):
        if (
            str(event.get("STATUS", "")).upper() == "CANCELLED"
            or "DTSTART" not in event
        ):
            continue
        value = event.decoded("DTSTART")
        if isinstance(value, datetime):
            when = value.astimezone()
            start_text = when.strftime("%H:%M") if when.date() == day else "En curso"
            sort_key = when.isoformat()
        else:
            start_text = "Todo el día"
            sort_key = ""
        events.append(
            (
                sort_key,
                {
                    "title": _short(event.get("SUMMARY"), "(sin título)"),
                    "start": start_text,
                },
            )
        )
    return [event for _, event in sorted(events, key=lambda item: item[0])]


def summary() -> str:
    """Format a briefing from bounded source data without asking a model."""
    try:
        with (get_config_dir() / "daily-brief.toml").open("rb") as config:
            keys = tomllib.load(config)
    except FileNotFoundError:
        keys = {}
    except (OSError, ValueError):
        return "No pude leer daily-brief.toml. Revisa que el archivo sea TOML válido."
    calendar_url = str(keys.get("google_calendar_ics", "")).strip()
    token = ""
    google_failed = False
    if brief_google.credential_path().is_file():
        try:
            token = brief_google.access_token()
        except (ImportError, OSError, RuntimeError, ValueError):
            google_failed = True
    now = datetime.now().astimezone()
    lines = [f"Resumen del {now:%d/%m/%Y}"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        mail = (
            pool.submit(brief_google.read_gmail, token, MAIL_LIMIT) if token else None
        )
        if calendar_url:
            calendar = pool.submit(read_calendar, calendar_url, now)
        elif token:
            calendar = pool.submit(brief_google.read_primary_calendar, token, now)
        else:
            calendar = None

        lines.append("Correo")
        if mail is None:
            lines.append(
                "No pude obtener acceso OAuth a Gmail; vuelve a conectar Google."
                if google_failed
                else "Gmail pendiente de conectar mediante OAuth."
            )
        else:
            try:
                headers, more = mail.result()
                messages = classify_mail(headers)
                lines.append(f"Revisé {len(messages)} asuntos recientes sin leer.")
                if more:
                    lines.append("Hay mensajes sin leer fuera de esta muestra.")
                urgent = [message for message in messages if message["signal"]]
                if urgent:
                    lines.append("Posibles urgencias, verifica en Gmail:")
                    for message in urgent:
                        lines.append(
                            f"• {message['subject']} — {message['sender']}. "
                            f"{message['signal']}."
                        )
                else:
                    lines.append("Sin señales de urgencia en los asuntos revisados.")
                action = [
                    message
                    for message in messages
                    if not message["signal"] and _ACTION.search(message["subject"])
                ]
                if action:
                    lines.append(
                        "Pendientes para revisar, sin plazo visible en el asunto:"
                    )
                    lines.extend(
                        f"• {message['subject']} — {message['sender']}"
                        for message in action
                    )
            except (OSError, RuntimeError, httpx.HTTPError, ValueError):
                lines.append("No pude leer Gmail. Revisa la conexión y los permisos.")

        lines.append("Agenda de hoy")
        if calendar is None:
            lines.append(
                "No pude obtener acceso OAuth a Calendar; vuelve a conectar Google."
                if google_failed
                else "Google Calendar pendiente de conectar."
            )
        else:
            try:
                events = calendar.result()
                lines.extend(
                    f"• {event['start']} · {event['title']}" for event in events
                )
                if not events:
                    lines.append("Sin citas en el calendario conectado.")
            except (OSError, RuntimeError, httpx.HTTPError, ValueError):
                lines.append("No pude leer Google Calendar. Revisa la conexión.")
    return "\n".join(lines)
