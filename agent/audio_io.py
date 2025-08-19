from __future__ import annotations
import os
import time
import queue
import tempfile
from typing import Optional

import numpy as np
import sounddevice as sd
import soundfile as sf


DEFAULT_SAMPLE_RATE = 16000
DEFAULT_CHANNELS = 1


def _rms_energy(audio_block: np.ndarray) -> float:
    if audio_block.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(np.square(audio_block.astype(np.float32)))))


def record_until_silence(
    output_wav_path: Optional[str] = None,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    channels: int = DEFAULT_CHANNELS,
    silence_threshold: float = 0.01,
    min_silence_duration: float = 1.2,
    max_duration: float = 30.0,
    blocksize: int = 1024,
) -> str:
    """Record microphone audio until a period of silence is detected or max duration is reached.

    Args:
        output_wav_path: If provided, save recording here; otherwise a temp file in data/sessions is used.
        sample_rate: Sample rate in Hz.
        channels: Number of channels.
        silence_threshold: RMS threshold below which audio is considered silence.
        min_silence_duration: Seconds of continuous silence required to stop recording.
        max_duration: Maximum recording length in seconds.
        blocksize: Frames per audio callback block.

    Returns:
        Path to saved WAV file.
    """
    audio_queue: "queue.Queue[np.ndarray]" = queue.Queue()
    frames: list[np.ndarray] = []

    def audio_callback(indata, frames_count, time_info, status):  # type: ignore[no-untyped-def]
        if status:
            # Avoid printing to keep voice-only experience clean.
            pass
        # Copy to avoid referencing memory that will change
        audio_queue.put(indata.copy())

    if output_wav_path is None:
        sessions_dir = os.path.join("data", "sessions")
        os.makedirs(sessions_dir, exist_ok=True)
        output_wav_path = os.path.join(
            sessions_dir, f"recording-{int(time.time())}.wav"
        )

    silence_required_blocks = int((min_silence_duration * sample_rate) / blocksize)
    silent_blocks = 0
    start_time = time.time()

    with sd.InputStream(
        samplerate=sample_rate,
        channels=channels,
        blocksize=blocksize,
        dtype="float32",
        callback=audio_callback,
    ):
        while True:
            try:
                block = audio_queue.get(timeout=0.5)
            except queue.Empty:
                block = np.zeros((blocksize, channels), dtype=np.float32)
            frames.append(block)

            energy = _rms_energy(block)
            if energy < silence_threshold:
                silent_blocks += 1
            else:
                silent_blocks = 0

            elapsed = time.time() - start_time
            if silent_blocks >= silence_required_blocks or elapsed >= max_duration:
                break

    audio = np.concatenate(frames, axis=0)
    # Mono
    if channels > 1:
        audio = np.mean(audio, axis=1, keepdims=False)
    sf.write(output_wav_path, audio, samplerate=sample_rate, subtype="PCM_16")
    return output_wav_path
