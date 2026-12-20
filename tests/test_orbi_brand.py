from __future__ import annotations

import re
from contextlib import contextmanager
from types import SimpleNamespace

from ultron.brand import ASSISTANT_NAME, WAKE_PATTERN, WAKE_WORD, creator_name
from ultron.engine.openai_compat_engines import OmniRouteEngine
from ultron.server import ultron_brain


def test_orbi_is_the_default_public_identity() -> None:
    assert ASSISTANT_NAME == "ORBI"
    assert WAKE_WORD == "Orbi"


def test_wake_pattern_handles_common_orbi_transcriptions() -> None:
    wake = re.compile(rf"\b{WAKE_PATTERN}\b", re.I)

    assert wake.search("Hey Orbi, what time is it?")
    assert wake.search("Orbit open the calendar")
    assert not wake.search("ordinary request")


def test_creator_prefers_orbi_environment(monkeypatch) -> None:
    monkeypatch.setenv("ULTRON_CREATOR", "Legacy")
    monkeypatch.setenv("ORBI_CREATOR", "Owner")

    assert creator_name() == "Owner"


def test_cloud_model_identity_is_normalized_to_orbi() -> None:
    assert OmniRouteEngine._persona("I am Nemotron.") == "I am ORBI."


def test_profile_is_only_sent_to_on_device_ollama(monkeypatch, tmp_path) -> None:
    (tmp_path / "PERFIL.md").write_text("Mi alias es Nube.", encoding="utf-8")
    monkeypatch.setattr(ultron_brain, "get_config_dir", lambda: tmp_path)
    monkeypatch.setattr(
        ultron_brain,
        "load_config",
        lambda: SimpleNamespace(
            engine=SimpleNamespace(default="ollama"),
            intelligence=SimpleNamespace(default_model="qwen3.5:4b"),
        ),
    )
    monkeypatch.delenv("ORBI_LOCAL_MODEL", raising=False)
    monkeypatch.delenv("OMNIROUTE_LOCAL_FALLBACK", raising=False)
    requests = []

    def post(url, *, json, **kwargs):
        requests.append(json)
        return ultron_brain.httpx.Response(
            200,
            json={"message": {"content": "Hola"}},
            request=ultron_brain.httpx.Request("POST", url),
        )

    monkeypatch.setattr(ultron_brain.httpx, "post", post)
    messages = [{"role": "user", "content": "Hola"}]
    for host in ("http://127.0.0.1:11434", "http://remote.example"):
        monkeypatch.setattr(ultron_brain, "LOCAL_URL", host)
        assert ultron_brain._local(messages)["content"] == "Hola"

    assert "Mi alias es Nube." in requests[0]["messages"][1]["content"]
    assert requests[1]["messages"][1:] == messages
    assert requests[0]["model"] == "qwen3.5:4b"


def test_spanish_identity_uses_verified_attribution(monkeypatch) -> None:
    from ultron.server import assistant_tools

    monkeypatch.setattr(assistant_tools, "is_own_echo", lambda text: False)
    messages = [{"role": "user", "content": "Orbi, ¿quién eres?"}]
    assert list(ultron_brain.reply_events("identity", messages, local_only=True)) == [
        "Soy ORBI, tu asistente personal basado en Open Ultron y OpenJarvis."
    ]


def test_ollama_stream_exposes_first_phrase_before_reading_the_rest(monkeypatch):
    from ultron.server import assistant_tools

    monkeypatch.setattr(assistant_tools, "is_own_echo", lambda text: False)
    monkeypatch.setattr(ultron_brain, "LOCAL_URL", "http://127.0.0.1:11434")
    monkeypatch.setenv("ORBI_LOCAL_MODEL", "qwen3.5:2b")
    seen = []

    def lines():
        yield '{"message":{"thinking":"ignorar"},"done":false}'
        yield '{"message":{"content":"Primera frase. "},"done":false}'
        seen.append("second chunk")
        yield '{"message":{"content":"Segunda frase."},"done":false}'
        yield '{"done":true}'

    @contextmanager
    def stream(method, url, *, json, trust_env, timeout):
        assert method == "POST"
        assert url.endswith("/api/chat")
        assert json["stream"] is True
        assert json["model"] == "qwen3.5:2b"
        assert json["think"] is False and trust_env is False
        yield SimpleNamespace(raise_for_status=lambda: None, iter_lines=lines)

    monkeypatch.setattr(ultron_brain.httpx, "stream", stream)
    messages = [{"role": "user", "content": "Cuéntame sobre los planetas."}]
    events = ultron_brain.reply_events("stream-test", messages, local_only=True)
    assert next(events)["type"] == "effort"
    assert next(events) == "Primera frase. "
    assert not seen
    assert list(events) == ["Segunda frase."]
    assert seen == ["second chunk"]
