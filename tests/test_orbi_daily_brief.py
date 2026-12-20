from datetime import datetime
from unittest.mock import MagicMock

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ultron.server import brief_google, daily_brief, ultron_brain


def test_gmail_uses_get_metadata_and_unread_labels_only(monkeypatch):
    requests = []

    def respond(request):
        requests.append(request)
        if request.url.path.endswith("/messages"):
            return httpx.Response(200, json={"messages": [{"id": "17"}]})
        return httpx.Response(
            200,
            json={
                "payload": {
                    "headers": [
                        {"name": "From", "value": "Equipo <equipo@example.test>"},
                        {"name": "Subject", "value": "Urgente: confirma hoy"},
                    ]
                }
            },
        )

    client = httpx.Client
    monkeypatch.setattr(
        brief_google.httpx,
        "Client",
        lambda **kwargs: client(transport=httpx.MockTransport(respond), **kwargs),
    )
    headers, more = brief_google.read_gmail("fake", 20)

    assert not more
    assert daily_brief.classify_mail(headers)[0]["signal"].startswith("El asunto")
    assert [request.method for request in requests] == ["GET", "GET"]
    assert requests[0].url.params.get_list("labelIds") == ["INBOX", "UNREAD"]
    assert "q" not in requests[0].url.params
    assert requests[1].url.params["format"] == "metadata"
    assert requests[1].url.params["fields"] == "payload(headers(name,value))"


def test_oauth_rejects_broader_or_partial_permissions():
    brief_google._require_scope(" ".join(reversed(brief_google.SCOPES)))
    with pytest.raises(RuntimeError):
        brief_google._require_scope(
            [*brief_google.SCOPES, "https://www.googleapis.com/auth/gmail.modify"]
        )
    with pytest.raises(RuntimeError):
        brief_google._require_scope([brief_google.SCOPES[0]])


def test_google_calendar_pages_events_via_get(monkeypatch):
    requests = []

    def respond(request):
        requests.append(request)
        assert request.url.path.endswith("/calendars/primary/events")
        if "pageToken" not in request.url.params:
            return httpx.Response(
                200,
                json={
                    "nextPageToken": "page-2",
                    "items": [{"summary": "Feriado", "start": {"date": "2026-12-20"}}],
                },
            )
        return httpx.Response(
            200,
            json={
                "items": [{"summary": "Cancelado", "status": "cancelled"}],
            },
        )

    client = httpx.Client
    monkeypatch.setattr(
        brief_google.httpx,
        "Client",
        lambda **kwargs: client(transport=httpx.MockTransport(respond), **kwargs),
    )
    now = datetime(2026, 12, 20, 8).astimezone()
    assert brief_google.read_primary_calendar("fake", now) == [
        {"title": "Feriado", "start": "Todo el día"},
    ]
    assert [request.method for request in requests] == ["GET", "GET"]
    assert requests[0].url.params["timeMin"].startswith("2026-12-20T00:00:00")
    assert requests[0].url.params["timeMax"].startswith("2026-12-21T00:00:00")


def test_calendar_feed_keeps_today_and_all_day_events(monkeypatch):
    fixture = b"""BEGIN:VCALENDAR\r
VERSION:2.0\r
BEGIN:VEVENT\r
UID:standup\r
DTSTART:20261218T093000\r
DTEND:20261218T100000\r
RRULE:FREQ=DAILY;COUNT=4\r
SUMMARY:Reunion diaria\r
END:VEVENT\r
BEGIN:VEVENT\r
UID:holiday\r
DTSTART;VALUE=DATE:20261220\r
DTEND;VALUE=DATE:20261221\r
SUMMARY:Evento de todo el dia\r
END:VEVENT\r
BEGIN:VEVENT\r
UID:cancelled\r
DTSTART:20261220T140000\r
DTEND:20261220T150000\r
STATUS:CANCELLED\r
SUMMARY:Cancelado\r
END:VEVENT\r
END:VCALENDAR\r
"""
    response = MagicMock()
    response.__enter__.return_value.iter_bytes.return_value = iter([fixture])
    stream = MagicMock(return_value=response)
    monkeypatch.setattr(daily_brief.httpx, "stream", stream)
    url = "https://calendar.google.com/calendar/ical/example/private-example/basic.ics"

    events = daily_brief.read_calendar(url, datetime(2026, 12, 20, 8).astimezone())

    assert events == [
        {"title": "Evento de todo el dia", "start": "Todo el día"},
        {"title": "Reunion diaria", "start": "09:30"},
    ]
    stream.assert_called_once_with("GET", url, timeout=12, follow_redirects=False)


def test_summary_distinguishes_missing_connections_and_empty_agenda(
    monkeypatch, tmp_path
):
    (tmp_path / "daily-brief.toml").write_text(
        'google_calendar_ics = "example"', encoding="utf-8"
    )
    monkeypatch.setattr(daily_brief, "get_config_dir", lambda: tmp_path)
    monkeypatch.setattr(daily_brief, "read_calendar", lambda url, now: [])

    text = daily_brief.summary()

    assert "Gmail pendiente de conectar" in text
    assert "Sin citas en el calendario conectado" in text


def test_brief_endpoint_refuses_remote_and_disables_caching(monkeypatch):
    app = FastAPI()
    app.include_router(ultron_brain.ultron_router)
    read = MagicMock(return_value="Una cita a las 09:30")
    monkeypatch.setattr(daily_brief, "summary", read)

    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        path = "/v1/ultron/daily-brief"
        relayed = client.post(path, json={}, headers={"X-Forwarded-For": "192.0.2.1"})
        cross_site = client.post(
            path, json={}, headers={"Origin": "https://example.test"}
        )
        assert relayed.status_code == cross_site.status_code == 403
        response = client.post(path, json={})

    assert response.json() == {"text": "Una cita a las 09:30"}
    assert response.headers["Cache-Control"] == "no-store"
    read.assert_called_once_with()
