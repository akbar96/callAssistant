import asyncio
import threading
import wave
from pathlib import Path


class AudioCapture:
    def __init__(self, sample_rate: int = 16000, channels: int = 1):
        self.sample_rate = sample_rate
        self.channels = channels
        self.is_capturing = False
        self._thread: threading.Thread | None = None
        self._audio_queue: asyncio.Queue = asyncio.Queue()
        self._wav_file: wave.Wave_write | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._stop_event = threading.Event()

    def start(self, wav_path: Path | None = None, loop: asyncio.AbstractEventLoop | None = None):
        if self.is_capturing:
            return
        if loop:
            self._loop = loop
        else:
            try:
                self._loop = asyncio.get_running_loop()
            except RuntimeError:
                self._loop = asyncio.new_event_loop()
        self._stop_event.clear()
        self.is_capturing = True
        if wav_path:
            self._open_wav(wav_path)
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if not self.is_capturing:
            return
        self.is_capturing = False
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=3)
            self._thread = None
        self._close_wav()

    def get_queue(self) -> asyncio.Queue:
        return self._audio_queue

    def _capture_loop(self):
        try:
            import pyaudiowpatch as pyaudio
            p = pyaudio.PyAudio()
            wasapi_info = None
            for i in range(p.get_device_count()):
                dev = p.get_device_info_by_index(i)
                if dev.get("isLoopbackDevice"):
                    wasapi_info = dev
                    break
            if not wasapi_info:
                for i in range(p.get_host_api_count()):
                    api = p.get_host_api_info_by_index(i)
                    if "wasapi" in api.get("name", "").lower():
                        default_dev = p.get_device_info_by_index(api["defaultOutputDevice"])
                        wasapi_info = default_dev
                        break
            if not wasapi_info:
                self.is_capturing = False
                return
            stream = p.open(
                format=pyaudio.paInt16,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=wasapi_info["index"],
                frames_per_buffer=8000,
            )
            while not self._stop_event.is_set():
                data = stream.read(8000, exception_on_overflow=False)
                self._on_audio_data(data)
            stream.stop_stream()
            stream.close()
            p.terminate()
        except ImportError:
            self.is_capturing = False
        except Exception:
            self.is_capturing = False

    def _on_audio_data(self, data: bytes):
        if self._wav_file:
            self._write_wav_chunk(data)
        try:
            self._audio_queue.put_nowait(data)
        except asyncio.QueueFull:
            pass

    def _open_wav(self, path: Path):
        self._wav_file = wave.open(str(path), 'wb')
        self._wav_file.setnchannels(self.channels)
        self._wav_file.setsampwidth(2)
        self._wav_file.setframerate(self.sample_rate)

    def _write_wav_chunk(self, data: bytes):
        if self._wav_file:
            self._wav_file.writeframes(data)

    def _close_wav(self):
        if self._wav_file:
            self._wav_file.close()
            self._wav_file = None
