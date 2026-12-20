"""Dedicated Google OAuth and GET-only API calls for the local ORBI brief."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from pathlib import Path
from threading import Lock
from typing import Any
from urllib.parse import quote

import httpx

from ultron.core.paths import get_config_dir
from ultron.security.file_utils import secure_write_json

SCOPES = (
    "https://www.googleapis.com/auth/gmail.metadata",
    "https://www.googleapis.com/auth/calendar.events.readonly",
)
TOKEN_URI = "https://oauth2.googleapis.com/token"
_AUTH_URI = "https://accounts.google.com/o/oauth2/v2/auth"
_TOKEN_LOCK = Lock()
_GMAIL = "https://gmail.googleapis.com/gmail/v1/users/me/messages"
_CALENDAR = "https://www.googleapis.com/calendar/v3/calendars/primary/events"


def credential_path() -> Path:
    return get_config_dir() / "orbi-brief-google-token.json"


def _require_scope(scopes: str | list[str] | tuple[str, ...] | None) -> None:
    granted = scopes.split() if isinstance(scopes, str) else scopes or ()
    if set(granted) != set(SCOPES):
        raise RuntimeError("El permiso concedido debe limitarse a estas dos lecturas.")


def connect(client_file: Path) -> None:
    """Run Google's official desktop consent under a dedicated local identity."""
    from google_auth_oauthlib.flow import InstalledAppFlow

    installed = json.loads(client_file.read_text(encoding="utf-8")).get("installed")
    if not installed:
        raise ValueError("Usa un cliente OAuth de tipo aplicación de escritorio.")
    # Pin Google endpoints even if the downloaded JSON was manually edited.
    client = {
        "installed": {
            "client_id": installed["client_id"],
            "client_secret": installed["client_secret"],
            "auth_uri": _AUTH_URI,
            "token_uri": TOKEN_URI,
        }
    }
    flow = InstalledAppFlow.from_client_config(
        client, scopes=SCOPES, autogenerate_code_verifier=True
    )
    credentials = flow.run_local_server(
        host="127.0.0.1",
        port=0,
        timeout_seconds=180,
        authorization_prompt_message=None,
        success_message="Vuelve a ORBI para comprobar la conexión.",
        prompt="consent",
    )
    _require_scope(flow.oauth2session.token.get("scope"))
    if not credentials.refresh_token:
        raise RuntimeError("Google no devolvió permiso de acceso sin conexión.")
    with _TOKEN_LOCK:
        secure_write_json(credential_path(), json.loads(credentials.to_json()))


def access_token() -> str:
    """Read and refresh only ORBI's dedicated metadata/event grant."""
    from google.auth.exceptions import GoogleAuthError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    with _TOKEN_LOCK:
        path = credential_path()
        data = json.loads(path.read_text(encoding="utf-8"))
        _require_scope(data.get("scopes"))
        if data.get("token_uri") != TOKEN_URI:
            raise RuntimeError("El archivo OAuth no utiliza el endpoint de Google.")
        credentials = Credentials.from_authorized_user_info(data)
        if not credentials.valid:
            try:
                credentials.refresh(Request())
            except GoogleAuthError as exc:
                raise RuntimeError("Vuelve a autorizar el resumen en ORBI.") from exc
            if credentials.granted_scopes is not None:
                _require_scope(credentials.granted_scopes)
            secure_write_json(path, json.loads(credentials.to_json()))
        if not credentials.token:
            raise RuntimeError("Google no devolvió un token válido.")
        return credentials.token


def _get(client: httpx.Client, url: str, params: dict[str, Any]) -> dict[str, Any]:
    response = client.get(url, params=params)
    response.raise_for_status()
    return response.json()


def read_gmail(token: str, limit: int) -> tuple[list[dict[str, str]], bool]:
    """List unread Inbox IDs and request only selected metadata for each."""
    with httpx.Client(headers={"Authorization": f"Bearer {token}"}, timeout=12) as api:
        result = _get(
            api,
            _GMAIL,
            {
                "labelIds": ["INBOX", "UNREAD"],
                "maxResults": limit,
                "fields": "messages(id),nextPageToken",
            },
        )

        def get_message(item: dict[str, str]) -> dict[str, str] | None:
            try:
                message = _get(
                    api,
                    f"{_GMAIL}/{quote(item['id'], safe='')}",
                    {
                        "format": "metadata",
                        "metadataHeaders": [
                            "From",
                            "Subject",
                            "Date",
                            "Importance",
                            "X-Priority",
                        ],
                        "fields": "payload(headers(name,value))",
                    },
                )
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 404:
                    return None  # The message disappeared between the list and read.
                raise
            return {
                header["name"].lower(): header["value"]
                for header in message.get("payload", {}).get("headers", [])
            }

        with ThreadPoolExecutor(max_workers=5) as pool:
            headers = list(pool.map(get_message, result.get("messages", [])[:limit]))
    return [header for header in headers if header is not None], bool(
        result.get("nextPageToken")
    )


def read_primary_calendar(token: str, now: datetime) -> list[dict[str, str]]:
    """List today's overlapping events from the authorized primary calendar."""
    day = now.date()
    start = datetime.combine(day, time.min).astimezone()
    end = datetime.combine(day + timedelta(days=1), time.min).astimezone()
    params = {
        "timeMin": start.isoformat(),
        "timeMax": end.isoformat(),
        "singleEvents": "true",
        "orderBy": "startTime",
        "maxResults": 250,
        "fields": "nextPageToken,items(summary,start,status)",
    }
    events = []
    with httpx.Client(headers={"Authorization": f"Bearer {token}"}, timeout=12) as api:
        pages_seen = set()
        while True:
            page = _get(api, _CALENDAR, params)
            for event in page.get("items", []):
                if event.get("status") == "cancelled":
                    continue
                when = event.get("start", {})
                if when.get("date"):
                    display = "Todo el día"
                elif when.get("dateTime"):
                    local = datetime.fromisoformat(when["dateTime"]).astimezone()
                    display = (
                        local.strftime("%H:%M") if local.date() == day else "En curso"
                    )
                else:
                    continue
                title = " ".join(str(event.get("summary") or "(sin título)").split())
                events.append({"title": title[:140], "start": display})
            token_next = page.get("nextPageToken")
            if not token_next:
                break
            if token_next in pages_seen:
                raise RuntimeError("Google Calendar devolvió una página repetida.")
            pages_seen.add(token_next)
            params["pageToken"] = token_next
    return events
