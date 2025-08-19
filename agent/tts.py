from __future__ import annotations

import io
import os
from typing import Optional

import numpy as np
import sounddevice as sd
from pydub import AudioSegment
import httpx
import pyttsx3


_engine: Optional[pyttsx3.Engine] = None


def _get_engine() -> pyttsx3.Engine:
	global _engine
	if _engine is None:
		_engine = pyttsx3.init()
		_engine.setProperty("rate", 175)
		_engine.setProperty("volume", 1.0)
	return _engine


def _speak_elevenlabs(text: str) -> bool:
	api_key = os.getenv("ELEVENLABS_API_KEY")
	if not api_key:
		return False
	voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")  # Rachel
	url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
	headers = {
		"xi-api-key": api_key,
		"Accept": "audio/mpeg",
		"Content-Type": "application/json",
	}
	payload = {
		"text": text,
		"model_id": "eleven_multilingual_v2",
		"voice_settings": {
			"stability": 0.35,
			"similarity_boost": 0.9,
			"style": 0.5,
			"use_speaker_boost": True,
		},
	}
	try:
		with httpx.Client(timeout=30.0) as client:
			resp = client.post(url, headers=headers, json=payload)
			resp.raise_for_status()
			mp3 = resp.content
			audio = AudioSegment.from_file(io.BytesIO(mp3), format="mp3")
			samples = np.array(audio.get_array_of_samples())
			if audio.channels > 1:
				samples = samples.reshape((-1, audio.channels))
			# Convert int16 to float32 in [-1, 1]
			sd.play(samples.astype(np.float32) / 32768.0, samplerate=audio.frame_rate)
			sd.wait()
			return True
	except Exception:
		return False


def speak(text: str, voice_name: Optional[str] = None) -> None:
	if not text:
		return
	# Try premium TTS first
	if _speak_elevenlabs(text):
		return
	# Fallback to local
	engine = _get_engine()
	if voice_name:
		for voice in engine.getProperty("voices"):
			if voice_name.lower() in voice.name.lower():
				engine.setProperty("voice", voice.id)
				break
	engine.say(text)
	engine.runAndWait()
