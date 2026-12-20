from pathlib import Path
import shutil

root = Path(r"C:\OpenJarvis")
tts = root / "src/openjarvis/speech/tts.py"
cfg = root / "src/openjarvis/config.py"
user_cfg = Path.home() / ".openjarvis" / "config.yaml"
model = root / "voices" / "en_US-ryan-high.onnx"

if not model.exists():
    raise SystemExit(f"Не найден файл модели: {model}")

for path in (tts, cfg, user_cfg):
    if not path.exists():
        raise SystemExit(f"Не найден файл: {path}")

def replace_once(text, old, new, filename):
    count = text.count(old)
    if count != 1:
        raise SystemExit(
            f"Ожидался один фрагмент в {filename}, найдено: {count}. "
            "Файл не изменён этим шагом."
        )
    return text.replace(old, new, 1)

s = tts.read_text(encoding="utf-8")
s = replace_once(
    s,
    "import tempfile\nfrom pathlib import Path",
    "import tempfile\nimport wave\nfrom pathlib import Path",
    str(tts),
)
speaker_class = '''

class PiperSpeaker:
    """Local offline speech synthesis through Piper."""

    name = "piper"

    def __init__(self, model_path: str) -> None:
        try:
            from piper import PiperVoice
        except ImportError as exc:
            raise SpeechError(
                f"Piper is not installed: {exc}",
                hint="Install it with: python -m pip install piper-tts",
            ) from exc

        path = Path(model_path).expanduser()
        if not path.is_absolute():
            path = Path.cwd() / path
        if not path.is_file():
            raise SpeechError(f"Piper model not found: {path}")

        try:
            self._voice = PiperVoice.load(str(path))
        except Exception as exc:
            raise SpeechError(f"Could not load Piper model: {exc}") from exc

        self._platform = get_adapter()

    def speak(self, text: str, *, block: bool = True) -> None:
        if not text.strip():
            return
        path = Path(tempfile.gettempdir()) / f"openjarvis_piper_{os.getpid()}.wav"
        try:
            with wave.open(str(path), "wb") as wav_file:
                self._voice.synthesize_wav(text, wav_file)
            self._platform.play_audio_file(path, block=block)
        except Exception as exc:
            raise SpeechError(f"Piper TTS failed: {exc}") from exc
        finally:
            if block:
                path.unlink(missing_ok=True)

    def stop(self) -> None:
        self._platform.stop_audio()

'''
s = replace_once(s, "\n\nclass ApiSpeaker:", speaker_class + "\nclass ApiSpeaker:", str(tts))
s = replace_once(
    s,
    '    if engine == "system":\n        return SystemSpeaker(speech.resolved_tts_voice("system"), speech.tts_rate_wpm)\n',
    '    if engine == "system":\n        return SystemSpeaker(speech.resolved_tts_voice("system"), speech.tts_rate_wpm)\n'
    '    if engine == "piper":\n        return PiperSpeaker(speech.resolved_tts_voice("piper"))\n',
    str(tts),
)

c = cfg.read_text(encoding="utf-8")
c = replace_once(
    c,
    'TTSEngine = Literal["edge", "system", "openai", "groq", "none"]',
    'TTSEngine = Literal["edge", "system", "openai", "groq", "piper", "none"]',
    str(cfg),
)
c = replace_once(
    c,
    '    "groq": "Fritz-PlayAI",\n    "none": "",',
    '    "groq": "Fritz-PlayAI",\n    "piper": r"C:\\OpenJarvis\\voices\\en_US-ryan-high.onnx",\n    "none": "",',
    str(cfg),
)
c = replace_once(
    c,
    'if self.tts_engine in ("edge", "system", "none"):',
    'if self.tts_engine in ("edge", "system", "piper", "none"):',
    str(cfg),
)

# Backups first; only then write the patched source.
for path in (tts, cfg, user_cfg):
    shutil.copy2(path, path.with_suffix(path.suffix + ".bak"))

tts.write_text(s, encoding="utf-8")
cfg.write_text(c, encoding="utf-8")

u = user_cfg.read_text(encoding="utf-8")
if "  tts_engine:" not in u or "  tts_fallback:" not in u:
    raise SystemExit("Исходники изменены, но параметры TTS в пользовательском config.yaml не найдены. Резервная копия создана.")
lines = u.splitlines()
for i, line in enumerate(lines):
    if line.lstrip().startswith("tts_engine:"):
        lines[i] = "    tts_engine: piper"
    elif line.lstrip().startswith("tts_voice:"):
        lines[i] = '    tts_voice: "C:\\\\OpenJarvis\\\\voices\\\\en_US-ryan-high.onnx"'
    elif line.lstrip().startswith("tts_fallback:"):
        lines[i] = "    tts_fallback: system"
user_cfg.write_text("\n".join(lines) + "\n", encoding="utf-8")

print("Готово: Piper добавлен, резервные копии созданы (.bak).")
print(f"Модель: {model}")
print(f"Конфиг: {user_cfg}")
