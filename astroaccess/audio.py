from __future__ import annotations

import math
import os
import subprocess
import struct
import tempfile
import wave
import asyncio
from pathlib import Path

from .lesson import Lesson
from .lesson_expansions import expanded_narration_lines
from .safe_io import safe_output_path, write_text


def narration_text(lesson: Lesson) -> str:
    return "\n\n".join(expanded_narration_lines(lesson))


def export_spoken_audio(lesson: Lesson, output_dir: Path, overwrite: bool = False) -> Path:
    target = safe_output_path(output_dir / f"{lesson.slug}-narration.wav", overwrite=overwrite)
    text = narration_text(lesson)
    if os.name == "nt" and _export_windows_sapi(text, target):
        stale_mp3 = output_dir / f"{lesson.slug}-narration.mp3"
        if stale_mp3.exists():
            stale_mp3.unlink()
        write_text(
            output_dir / f"{lesson.slug}-audio-note.txt",
            "Generated spoken narration audio with Windows Speech API.",
            overwrite=True,
        )
        return target

    edge_target = safe_output_path(output_dir / f"{lesson.slug}-narration.mp3", overwrite=overwrite)
    if _export_edge_tts(text, edge_target):
        if target.exists():
            target.unlink()
        write_text(
            output_dir / f"{lesson.slug}-audio-note.txt",
            "Generated spoken narration audio with edge-tts online neural voice.",
            overwrite=True,
        )
        return edge_target

    try:
        import pyttsx3

        engine = pyttsx3.init()
        engine.setProperty("rate", 145)
        engine.setProperty("volume", 0.95)
        engine.save_to_file(text, str(target))
        engine.runAndWait()
        if target.exists() and target.stat().st_size > 1000:
            stale_mp3 = output_dir / f"{lesson.slug}-narration.mp3"
            if stale_mp3.exists():
                stale_mp3.unlink()
            return target
    except Exception:
        pass

    return export_cue_audio(lesson, output_dir=output_dir, overwrite=True, target=target)


def _export_edge_tts(text: str, target: Path) -> bool:
    try:
        import edge_tts

        async def _run() -> None:
            communicate = edge_tts.Communicate(text, voice="en-US-JennyNeural", rate="-8%")
            await communicate.save(str(target))

        asyncio.run(_run())
    except Exception:
        return False
    return target.exists() and target.stat().st_size > 4000


def _export_windows_sapi(text: str, target: Path) -> bool:
    """Create spoken WAV audio via Windows System.Speech when available."""
    target.parent.mkdir(parents=True, exist_ok=True)
    script = """
param(
  [string]$TextPath,
  [string]$OutputPath
)
Add-Type -AssemblyName System.Speech
$text = Get-Content -Raw -LiteralPath $TextPath
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$synth.Rate = -2
$synth.Volume = 95
$synth.SetOutputToWaveFile($OutputPath)
$synth.Speak($text)
$synth.Dispose()
"""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp = Path(temp_dir)
        text_path = temp / "narration.txt"
        script_path = temp / "speak.ps1"
        text_path.write_text(text, encoding="utf-8")
        script_path.write_text(script, encoding="utf-8")
        try:
            result = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    str(script_path),
                    "-TextPath",
                    str(text_path),
                    "-OutputPath",
                    str(target),
                ],
                capture_output=True,
                text=True,
                timeout=90,
            )
        except Exception:
            return False
    return result.returncode == 0 and target.exists() and target.stat().st_size > 4000


def export_cue_audio(
    lesson: Lesson,
    output_dir: Path,
    overwrite: bool = False,
    target: Path | None = None,
) -> Path:
    target = target or safe_output_path(output_dir / f"{lesson.slug}-narration-cues.wav", overwrite=overwrite)
    sample_rate = 22050
    amplitude = 9000
    frames: list[bytes] = []
    for index, _line in enumerate(lesson.narration):
        frequency = 440 + (index % 4) * 55
        tone_seconds = 0.18
        pause_seconds = 0.22
        for n in range(int(sample_rate * tone_seconds)):
            value = int(amplitude * math.sin(2 * math.pi * frequency * n / sample_rate))
            frames.append(struct.pack("<h", value))
        for _ in range(int(sample_rate * pause_seconds)):
            frames.append(struct.pack("<h", 0))

    with wave.open(str(target), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(b"".join(frames))
    note = (
        "Generated fallback cue audio because spoken TTS was unavailable or failed. "
        "Each tone marks a narration line/pause."
    )
    write_text(output_dir / f"{lesson.slug}-audio-note.txt", note, overwrite=overwrite)
    return target
