from __future__ import annotations

import os
from typing import Optional

from openai import OpenAI


def transcribe_audio(file_path: str, model: str = "whisper-1") -> str:
    """Transcribe an audio file using OpenAI Whisper API.
    
    Supports various audio formats including WAV, MP3, MP4, M4A, WebM, etc.
    
    Environment:
        OPENAI_API_KEY must be set.
    """
    if not os.path.exists(file_path):
        print(f"DEBUG: Audio file not found: {file_path}")
        return ""

    try:
        client = OpenAI()
        with open(file_path, "rb") as audio_file:
            print(f"DEBUG: Sending audio file to Whisper: {file_path}")
            response = client.audio.transcriptions.create(
                model=model,
                file=audio_file,
                response_format="json",
                temperature=0.0,
            )
        text: Optional[str] = getattr(response, "text", None)
        result = text.strip() if text else ""
        print(f"DEBUG: Whisper response: '{result}'")
        return result
    except Exception as e:
        print(f"DEBUG: Whisper API error: {e}")
        
        # Fallback: Try local STT if available
        try:
            import speech_recognition as sr
            print(f"DEBUG: Trying local STT fallback...")
            
            # Try to recognize directly from the file
            recognizer = sr.Recognizer()
            
            with sr.AudioFile(file_path) as source:
                audio = recognizer.record(source)
                text = recognizer.recognize_google(audio)
                print(f"DEBUG: Local STT response: '{text}'")
                return text.strip()
                
        except Exception as local_error:
            print(f"DEBUG: Local STT also failed: {local_error}")
            return ""
