from __future__ import annotations

import json
from typing import List, Dict, Optional

from groq import Groq


SYSTEM_PROMPT = (
    "You are a concise, friendly voice interview agent for an AI/Data Science program. "
    "Rules: Ask ONE short question at a time. Avoid meta-commentary. No disclaimers. "
    "Keep it conversational."
)

# Preference order; actual availability is checked dynamically
PREFERRED_MODELS: List[str] = [
	"llama-3.3-70b-versatile",
	"llama-3.2-11b-text-preview",
	"llama-3.2-3b-preview",
	"llama-3.1-8b-instant",
	"mixtral-8x7b-32768",
]

_cached_model_id: Optional[str] = None


def _client() -> Groq:
	return Groq()


def _pick_available_model(client: Groq) -> str:
	global _cached_model_id
	if _cached_model_id:
		return _cached_model_id
	# List models from Groq and pick the first match from our preference order
	try:
		available_ids = {m.id for m in client.models.list().data}
		for mid in PREFERRED_MODELS:
			if mid in available_ids:
				_cached_model_id = mid
				return mid
		# Fallback: pick any Llama model if present
		for mid in available_ids:
			if "llama" in mid:
				_cached_model_id = mid
				return mid
		# Last resort: pick any available model
		if available_ids:
			_cached_model_id = next(iter(available_ids))
			return _cached_model_id
	except Exception:
		# If listing fails, try a reasonable default that tends to be available
		_cached_model_id = PREFERRED_MODELS[0]
		return _cached_model_id
	# Should not reach


def _chat(client: Groq, messages: List[Dict[str, str]], model: Optional[str] = None, temperature: float = 0.7) -> str:
	global _cached_model_id
	# Determine model to use
	model_id = model or _pick_available_model(client)
	try:
		resp = client.chat.completions.create(
			model=model_id,
			messages=messages,
			temperature=temperature,
		)
		return (resp.choices[0].message.content or "").strip()
	except Exception as e:
		msg = str(e).lower()
		# Handle decommissioned/invalid model: clear cache and try next
		if "decommissioned" in msg or "invalid" in msg or "unsupported" in msg:
			_cached_model_id = None
			# Try again with a different choice
			alt_model = _pick_available_model(client)
			resp = client.chat.completions.create(
				model=alt_model,
				messages=messages,
				temperature=temperature,
			)
			return (resp.choices[0].message.content or "").strip()
		# Re-raise other exceptions
		raise


def generate_question_for_topic(transcript: str, topic: str, model: Optional[str] = None) -> str:
	"""Ask the LLM to craft the next question for the given topic based on prior transcript."""
	prompt = (
		"Conversation so far (Agent/User turns):\n" + transcript + "\n\n"
		f"Please ask the next interview question about: '{topic}'. "
		"Ask ONLY the question, no preamble or commentary."
	)

	client = _client()
	content = _chat(
		client,
		messages=[
			{"role": "system", "content": SYSTEM_PROMPT},
			{"role": "user", "content": prompt},
		],
		temperature=0.7,
		model=model,
	)
	return content


def summarize_interview_to_json(transcript: str, model: Optional[str] = None) -> Dict:
	"""Summarize the interview and extract structured fields."""
	prompt = (
		"Summarize the interview below and extract key fields. "
		"Respond with STRICT JSON only, no prose. Schema:\n"
		"{\n  \"name\": string,\n  \"background\": string,\n  \"interest\": string,\n  \"experience\": string,\n  \"short_term_goals\": string,\n  \"long_term_goals\": string,\n  \"readiness\": string,\n  \"start_timing\": string,\n  \"summary\": string\n}\n\n"
		"Interview transcript (Agent/User lines):\n" + transcript
	)

	client = _client()
	content = _chat(
		client,
		messages=[
			{"role": "system", "content": "You are a precise JSON generator. Output JSON only."},
			{"role": "user", "content": prompt},
		],
		temperature=0.2,
		model=model,
	)
	try:
		return json.loads(content)
	except json.JSONDecodeError:
		return {
			"name": "",
			"background": "",
			"interest": "",
			"experience": "",
			"short_term_goals": "",
			"long_term_goals": "",
			"readiness": "",
			"start_timing": "",
			"summary": content,
		}


def generate_acknowledgement(transcript: str, last_user_answer: str, model: Optional[str] = None) -> str:
	"""Generate a short, human-sounding acknowledgement (<= 15 words). No questions, no preamble."""
	client = _client()
	content = _chat(
		client,
		messages=[
			{"role": "system", "content": "You acknowledge answers warmly. Keep replies under 15 words, no questions."},
			{"role": "user", "content": f"Conversation so far:\n{transcript}\n\nUser just said:\n{last_user_answer}\n\nRespond with a short acknowledgement only."},
		],
		temperature=0.6,
		model=model,
	)
	# Ensure no trailing question
	if content.strip().endswith("?"):
		content = content.strip().rstrip("?")
	return content.strip()


def generate_clarifying_followup(transcript: str, last_user_answer: str, model: Optional[str] = None) -> str:
	"""Optionally ask a single clarifying question if the last answer is ambiguous.
	Return an empty string if no clarification is needed."""
	client = _client()
	content = _chat(
		client,
		messages=[
			{"role": "system", "content": "If the user's answer is ambiguous or missing key details, ask ONE short clarifying question. Otherwise respond exactly with 'OK'."},
			{"role": "user", "content": f"Conversation so far:\n{transcript}\n\nUser just said:\n{last_user_answer}\n\n"},
		],
		temperature=0.3,
		model=model,
	)
	text = content.strip()
	return "" if text.upper() == "OK" else text
