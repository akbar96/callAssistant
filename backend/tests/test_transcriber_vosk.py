import pytest
import asyncio
import json
from unittest.mock import MagicMock, patch, AsyncMock
from src.transcriber_vosk import VoskTranscriber

@pytest.fixture
def mock_recognizer():
    rec = MagicMock()
    rec.AcceptWaveform.return_value = True
    rec.Result.return_value = json.dumps({"text": "hello world"})
    rec.PartialResult.return_value = json.dumps({"partial": "hello"})
    return rec

def test_transcriber_init():
    with patch('src.transcriber_vosk.vosk') as mock_vosk:
        mock_vosk.Model.return_value = MagicMock()
        t = VoskTranscriber(model_path="fake/path")
        assert t.is_running is False

def test_process_chunk_final(mock_recognizer):
    with patch('src.transcriber_vosk.vosk') as mock_vosk:
        mock_vosk.Model.return_value = MagicMock()
        mock_vosk.KaldiRecognizer.return_value = mock_recognizer
        t = VoskTranscriber(model_path="fake/path")
        t._recognizer = mock_recognizer
        result = t._process_chunk(b'\x00\x00' * 1600)
        assert result is not None
        assert result["type"] == "final"
        assert result["text"] == "hello world"

def test_process_chunk_partial(mock_recognizer):
    mock_recognizer.AcceptWaveform.return_value = False
    with patch('src.transcriber_vosk.vosk') as mock_vosk:
        mock_vosk.Model.return_value = MagicMock()
        mock_vosk.KaldiRecognizer.return_value = mock_recognizer
        t = VoskTranscriber(model_path="fake/path")
        t._recognizer = mock_recognizer
        result = t._process_chunk(b'\x00\x00' * 1600)
        assert result is not None
        assert result["type"] == "partial"
        assert result["text"] == "hello"

def test_process_chunk_empty_text(mock_recognizer):
    mock_recognizer.AcceptWaveform.return_value = True
    mock_recognizer.Result.return_value = json.dumps({"text": ""})
    with patch('src.transcriber_vosk.vosk') as mock_vosk:
        mock_vosk.Model.return_value = MagicMock()
        t = VoskTranscriber(model_path="fake/path")
        t._recognizer = mock_recognizer
        result = t._process_chunk(b'\x00\x00' * 1600)
        assert result is None

@pytest.mark.asyncio
async def test_transcription_loop():
    audio_queue = asyncio.Queue()
    results = []
    with patch('src.transcriber_vosk.vosk') as mock_vosk:
        mock_vosk.Model.return_value = MagicMock()
        rec = MagicMock()
        rec.AcceptWaveform.return_value = True
        rec.Result.return_value = json.dumps({"text": "test result"})
        mock_vosk.KaldiRecognizer.return_value = rec
        t = VoskTranscriber(model_path="fake/path")
        t._recognizer = rec

        async def on_transcript(result):
            results.append(result)

        await audio_queue.put(b'\x00\x00' * 1600)
        await audio_queue.put(None)  # stop signal
        await t.run(audio_queue, on_transcript)
        assert len(results) == 1
        assert results[0]["text"] == "test result"
