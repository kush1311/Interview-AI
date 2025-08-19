from __future__ import annotations

import os
import sys

try:
    from dotenv import load_dotenv  # type: ignore
except Exception:
    def load_dotenv() -> None:  # type: ignore
        return None

from agent.session import SessionLogger
from agent.interview_flow import InterviewFlow


def ensure_api_keys() -> bool:
    has_openai = bool(os.getenv("OPENAI_API_KEY"))
    has_groq = bool(os.getenv("GROQ_API_KEY"))
    return has_openai and has_groq


def main_cli() -> int:
    load_dotenv()
    if not ensure_api_keys():
        return 1

    session = SessionLogger()
    flow = InterviewFlow(session)

    try:
        flow.run()
    except KeyboardInterrupt:
        pass
    except Exception:
        try:
            from agent.tts import speak
            speak("An unexpected error occurred. Please try again later.")
        except Exception:
            pass
    finally:
        session.save()

    return 0


def main_gui() -> int:
    from ui.app import main as gui_main
    return gui_main()


def main_web() -> int:
    import uvicorn
    # FastAPI app in web.server
    uvicorn.run("web.server:app", host="127.0.0.1", port=8000, reload=False)
    return 0


def main() -> int:
    load_dotenv()
    mode = os.getenv("MODE", "web")  # web | gui | cli
    if mode == "cli":
        return main_cli()
    if mode == "gui":
        return main_gui()
    return main_web()


if __name__ == "__main__":
    raise SystemExit(main())
