from __future__ import annotations

import time
from typing import List

from .tts import speak
from .audio_io import record_until_silence
from .stt import transcribe_audio
from .llm import (
    generate_question_for_topic,
    summarize_interview_to_json,
    generate_acknowledgement,
    generate_clarifying_followup,
)
from .session import SessionLogger


TOPICS: List[str] = [
    "your full name and background",
    "why you are interested in joining the program",
    "your experience with data science or AI",
    "your short-term and long-term goals",
    "whether you're ready to start immediately, and if not, when"
]


class InterviewFlow:
    def __init__(self, session: SessionLogger) -> None:
        self.session = session

    def _beep(self) -> None:
        # Simple cue to indicate recording has started
        speak("ding")

    def _ask_and_get_answer(self, question: str) -> str:
        self.session.log_agent(question)
        speak(question)

        # Beep then record user's response
        self._beep()
        wav_path = record_until_silence()
        text = transcribe_audio(wav_path)

        if len(text.strip()) < 2:
            reprompt = "Sorry, I didn't quite catch that. Could you please repeat?"
            self.session.log_agent(reprompt)
            speak(reprompt)
            self._beep()
            wav_path = record_until_silence()
            text = transcribe_audio(wav_path)

        self.session.log_user(text)

        # Acknowledge
        ack = generate_acknowledgement(self.session.transcript(), text)
        if ack:
            self.session.log_agent(ack)
            speak(ack)

        # Optional clarifying follow-up (one shot)
        follow = generate_clarifying_followup(self.session.transcript(), text)
        if follow:
            self.session.log_agent(follow)
            speak(follow)
            self._beep()
            wav_path = record_until_silence()
            clar_text = transcribe_audio(wav_path)
            self.session.log_user(clar_text)

        return text

    def run(self) -> None:
        # Small-talk opener
        opener = "Hi! Great to meet you. I’ll ask a few quick questions about your background. Ready?"
        self.session.log_agent(opener)
        speak(opener)

        # Short ready check
        self._beep()
        ready_path = record_until_silence(max_duration=5.0)
        ready = transcribe_audio(ready_path)
        if len(ready.strip()) < 2:
            speak("No worries, I’ll begin now.")
        else:
            self.session.log_user(ready)

        # Ask each topic with an LLM-crafted question
        for topic in TOPICS:
            transcript = self.session.transcript()
            question = generate_question_for_topic(transcript=transcript, topic=topic)
            if not question.endswith("?"):
                question = question.strip() + "?"
            self._ask_and_get_answer(question)

        closing = "Thanks for your answers. Give me a moment to prepare a brief summary."
        self.session.log_agent(closing)
        speak(closing)

        transcript = self.session.transcript()
        summary = summarize_interview_to_json(transcript)
        self.session.summary = summary

        brief = []
        if summary.get("name"):
            brief.append(f"{summary['name']}")
        if summary.get("readiness"):
            brief.append(f"Readiness: {summary['readiness']}")
        spoken_summary = ", ".join(brief) if brief else "Summary prepared."
        self.session.log_agent(spoken_summary)
        speak(spoken_summary)

        goodbye = "This concludes the interview. Thank you for your time."
        self.session.log_agent(goodbye)
        speak(goodbye)
