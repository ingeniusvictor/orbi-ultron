import logging
from io import BytesIO
from unittest.mock import Mock

import numpy as np
import pytest

from ultron import ultron_desktop
from ultron.speech import kokoro_tts


@pytest.mark.parametrize(
    ("settings", "mode"),
    [
        ({}, "edge"),
        ({"private_voice": True}, "sapi"),
        ({"voice_mode": "kokoro"}, "kokoro"),
    ],
)
def test_desktop_voice_preserves_existing_preferences(settings, mode):
    assert ultron_desktop._voice_mode(settings) == mode


def test_desktop_kokoro_is_local_and_the_daily_brief_uses_windows_voice(monkeypatch):
    sf = pytest.importorskip("soundfile")
    wav = BytesIO()
    sf.write(wav, np.array([0.0, 0.5, -0.5]), 24000, format="WAV")
    backend = Mock()
    backend.synthesize.return_value.audio = wav.getvalue()
    create_backend = Mock(return_value=backend)
    monkeypatch.setattr(kokoro_tts, "KokoroTTSBackend", create_backend)
    mouth = ultron_desktop.Mouth.__new__(ultron_desktop.Mouth)
    mouth.s = {"voice_mode": "kokoro"}
    mouth._kokoro = None
    mouth._edge = Mock(side_effect=AssertionError("Cloud voice should stay unused"))

    assert mouth._synthesize("Resumen diario", private=True) is None
    create_backend.assert_not_called()
    samples, rate = mouth._synthesize("Hola, soy ORBI", private=False)
    assert len(samples) == 3
    assert rate == 24000
    create_backend.assert_called_once_with(device="cpu", local_files_only=True)
    backend.synthesize.assert_called_once_with("Hola, soy ORBI", voice_id="ef_dora")

    backend.synthesize.side_effect = OSError("Model files missing")
    assert mouth._synthesize("Prueba local", private=False) is None
    mouth._edge.assert_not_called()


def test_voice_timing_includes_output_latency_and_leading_silence(caplog):
    with caplog.at_level(logging.INFO, logger="ultron.desktop"):
        timing = ultron_desktop.VoiceTiming(
            speech_end=1.0,
            stt_start=2.1,
            stt_end=2.6,
            reply_start=2.7,
            first_text=3.0,
            queued=3.5,
            synth_start=3.6,
            synth_end=4.2,
        )
        timing.report(4.3, 0.2, (np.array([0.0, 0.0, 0.5]), 100))

    assert "fin_a_audio_ms=3520" in caplog.text
    assert "deteccion_ms=1100 stt_ms=500 texto_ms=300 frase_ms=800" in caplog.text
    assert "cola_ms=100 tts_ms=600 salida_ms=320" in caplog.text
