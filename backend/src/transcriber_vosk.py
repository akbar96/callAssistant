import asyncio
import json
import time
import vosk

class VoskTranscriber:
    def __init__(self, model_path: str, sample_rate: int = 16000):
        self.sample_rate = sample_rate
        self.is_running = False
        vosk.SetLogLevel(-1)
        self._model = vosk.Model(model_path)
        self._recognizer = vosk.KaldiRecognizer(self._model, sample_rate)
        self._start_time: float = 0

    def _process_chunk(self, data: bytes) -> dict | None:
        if self._recognizer.AcceptWaveform(data):
            result = json.loads(self._recognizer.Result())
            text = result.get("text", "").strip()
            if not text:
                return None
            return {
                "type": "final",
                "text": text,
                "timestamp": round(time.time() - self._start_time, 1),
            }
        else:
            result = json.loads(self._recognizer.PartialResult())
            text = result.get("partial", "").strip()
            if not text:
                return None
            return {
                "type": "partial",
                "text": text,
                "timestamp": round(time.time() - self._start_time, 1),
            }

    async def run(self, audio_queue: asyncio.Queue, on_transcript) -> None:
        self.is_running = True
        self._start_time = time.time()
        try:
            while self.is_running:
                data = await audio_queue.get()
                if data is None:
                    break
                result = self._process_chunk(data)
                if result:
                    await on_transcript(result)
        finally:
            self.is_running = False

    def stop(self):
        self.is_running = False
