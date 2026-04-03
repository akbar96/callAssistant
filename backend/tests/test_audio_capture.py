import pytest
import asyncio
import wave
from unittest.mock import MagicMock, patch
from src.audio_capture import AudioCapture

def test_audio_capture_init():
    ac = AudioCapture()
    assert ac.is_capturing is False
    assert ac.sample_rate == 16000
    assert ac.channels == 1

def test_start_sets_capturing_flag():
    ac = AudioCapture()
    with patch.object(ac, '_capture_loop'):
        ac.start()
        assert ac.is_capturing is True
        ac.stop()
        assert ac.is_capturing is False

def test_wav_writer_creates_file(tmp_path):
    wav_path = tmp_path / "test.wav"
    ac = AudioCapture()
    ac._open_wav(wav_path)
    ac._write_wav_chunk(b'\x00\x00' * 1600)
    ac._close_wav()
    assert wav_path.exists()
    with wave.open(str(wav_path), 'rb') as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 16000

def test_audio_callback_queues_data():
    ac = AudioCapture()
    ac._audio_queue = asyncio.Queue()
    test_data = b'\x00\x01' * 800
    ac._loop = asyncio.new_event_loop()
    ac._audio_queue = asyncio.Queue()
    ac._on_audio_data(test_data)
    assert not ac._audio_queue.empty()
    ac._loop.close()

def test_stop_without_start():
    ac = AudioCapture()
    ac.stop()
    assert ac.is_capturing is False
