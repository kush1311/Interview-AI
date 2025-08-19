from __future__ import annotations

import io
import os
import time
from typing import Dict, Any

from fastapi import FastAPI, UploadFile, File, Query
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydub import AudioSegment
import httpx

from agent.session import SessionLogger
from agent.interview_flow import TOPICS
from agent.stt import transcribe_audio
from agent.llm import generate_question_for_topic, summarize_interview_to_json, generate_acknowledgement, generate_clarifying_followup

app = FastAPI()

_sessions: Dict[str, SessionLogger] = {}


@app.post("/api/start")
async def start_session() -> Dict[str, Any]:
	sid = str(int(time.time()))
	sess = SessionLogger()
	_sessions[sid] = sess
	greeting = "Hi! Great to meet you. I’ll ask a few quick questions about your background. Ready?"
	sess.log_agent(greeting)
	return {"session_id": sid, "greeting": greeting, "topics": TOPICS}


@app.get("/api/next_question")
async def next_question(session_id: str, topic_idx: int) -> Dict[str, Any]:
	sess = _sessions.get(session_id)
	if not sess:
		return {"error": "invalid session"}
	transcript = sess.transcript()
	q = generate_question_for_topic(transcript, TOPICS[topic_idx])
	if not q.endswith("?"):
		q = q.strip() + "?"
	sess.log_agent(q)
	return {"question": q}


@app.post("/api/answer")
async def post_answer(session_id: str = Query(...), topic_idx: str = Query(...), file: UploadFile = File(...)) -> Dict[str, Any]:
	print(f"DEBUG: Answer received for session {session_id}, topic {topic_idx}")
	print(f"DEBUG: File info - filename: {file.filename}, content_type: {file.content_type}, size: {file.size}")
	
	# Convert topic_idx to int, handle potential conversion errors
	try:
		topic_idx_int = int(topic_idx)
	except ValueError:
		print(f"DEBUG: Invalid topic_idx: {topic_idx}")
		return {"error": "invalid topic_idx"}
	
	sess = _sessions.get(session_id)
	if not sess:
		print(f"DEBUG: Session {session_id} not found")
		return {"error": "invalid session"}
	
	try:
		# Handle audio files
		data = await file.read()
		print(f"DEBUG: Audio data size: {len(data)} bytes")
		
		# Try to process audio with pydub
		try:
			audio = AudioSegment.from_file(io.BytesIO(data))
			os.makedirs("data/uploads", exist_ok=True)
			wav_path = os.path.join("data/uploads", f"{session_id}-{topic_idx_int}.wav")
			audio.export(wav_path, format="wav")
			print(f"DEBUG: Audio converted and saved to: {wav_path}")
		except Exception as audio_error:
			print(f"DEBUG: Audio processing failed: {audio_error}")
			# Fallback: try to use the raw audio file directly with Whisper
			os.makedirs("data/uploads", exist_ok=True)
			raw_path = os.path.join("data/uploads", f"{session_id}-{topic_idx_int}.webm")
			with open(raw_path, "wb") as f:
				f.write(data)
			print(f"DEBUG: Raw audio saved to: {raw_path}")
			
			# Try to transcribe the raw audio file directly
			try:
				text = transcribe_audio(raw_path)
				print(f"DEBUG: Raw audio transcribed: '{text}'")
				if text and text.strip():
					# Success! Log the user response
					sess.log_user(text)
					print(f"DEBUG: User response logged. Total turns: {len(sess.turns)}")
					
					# Generate responses
					ack = generate_acknowledgement(sess.transcript(), text)
					follow = generate_clarifying_followup(sess.transcript(), text)
					
					return {"text": text, "ack": ack, "follow": follow}
				else:
					# Transcription failed
					text = "[Audio received but transcription failed - please try speaking again]"
					sess.log_user(text)
					return {"text": text, "ack": "I couldn't understand that. Could you please repeat?", "follow": None}
			except Exception as stt_error:
				print(f"DEBUG: STT failed: {stt_error}")
				text = "[Audio received but transcription failed - please try speaking again]"
				sess.log_user(text)
				return {"text": text, "ack": "I couldn't understand that. Could you please repeat?", "follow": None}
		
		# Transcribe audio
		text = transcribe_audio(wav_path)
		print(f"DEBUG: Transcribed text: '{text}'")
		
		# Log user response
		sess.log_user(text)
		print(f"DEBUG: User response logged. Total turns: {len(sess.turns)}")
		
		# Generate responses
		ack = generate_acknowledgement(sess.transcript(), text)
		follow = generate_clarifying_followup(sess.transcript(), text)
		
		return {"text": text, "ack": ack, "follow": follow}
		
	except Exception as e:
		print(f"DEBUG: Unexpected error in post_answer: {e}")
		return {"error": f"Processing failed: {str(e)}"}


@app.post("/api/finalize")
async def finalize(session_id: str | None = None) -> Dict[str, Any]:
	# Accept session_id possibly from query param or env; keep simple
	if not session_id:
		return {"error": "missing session_id"}
	sess = _sessions.get(session_id)
	if not sess:
		return {"error": "invalid session"}
	
	print(f"DEBUG: Finalizing session {session_id}")
	print(f"DEBUG: Total turns: {len(sess.turns)}")
	print(f"DEBUG: Transcript: {sess.transcript()}")
	
	summary = summarize_interview_to_json(sess.transcript())
	sess.summary = summary
	json_path = sess.save()
	
	# Get the CSV path as well
	csv_path = sess.save_as_csv()
	
	print(f"DEBUG: Session saved to JSON: {json_path}")
	print(f"DEBUG: Session saved to CSV: {csv_path}")
	
	return {
		"summary": summary, 
		"json_path": json_path,
		"csv_path": csv_path,
		"message": "Session data saved as both JSON and CSV files"
	}


@app.get("/api/download_csv")
async def download_csv(path: str = Query(...)) -> FileResponse:
	"""Download CSV file"""
	if not path or not os.path.exists(path):
		return JSONResponse({"error": "file not found"}, status_code=404)
	
	# Security check: ensure path is within data/sessions directory
	if not path.startswith("data/sessions/") or ".." in path:
		return JSONResponse({"error": "invalid path"}, status_code=400)
	
	return FileResponse(path, media_type="text/csv", filename=os.path.basename(path))


@app.get("/api/download_json")
async def download_json(path: str = Query(...)) -> FileResponse:
	"""Download JSON file"""
	if not path or not os.path.exists(path):
		return JSONResponse({"error": "file not found"}, status_code=404)
	
	# Security check: ensure path is within data/sessions directory
	if not path.startswith("data/sessions/") or ".." in path:
		return JSONResponse({"error": "invalid path"}, status_code=400)
	
	return FileResponse(path, media_type="application/json", filename=os.path.basename(path))


@app.get("/api/tts")
async def tts(text: str = Query(..., max_length=1000)):
	api_key = os.getenv("ELEVENLABS_API_KEY")
	voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")  # Rachel default
	if not api_key:
		return JSONResponse({"error": "no_tts"}, status_code=404)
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
			"use_speaker_boost": True
		},
	}
	async with httpx.AsyncClient(timeout=30.0) as client:
		resp = await client.post(url, headers=headers, json=payload)
		if resp.status_code != 200:
			return JSONResponse({"error": "tts_failed", "status": resp.status_code}, status_code=502)
		return StreamingResponse(io.BytesIO(resp.content), media_type="audio/mpeg")


# Static files (SPA)
app.mount("/", StaticFiles(directory="web/static", html=True), name="static")
