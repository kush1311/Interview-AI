from __future__ import annotations

import os
from groq import Groq

try:
	from dotenv import load_dotenv
except Exception:
	def load_dotenv() -> None:
		return None

PREFERRED = [
	"llama-3.3-70b-versatile",
	"llama-3.2-11b-text-preview",
	"llama-3.2-3b-preview",
	"llama-3.1-8b-instant",
	"mixtral-8x7b-32768",
]


def main() -> int:
	load_dotenv()
	client = Groq()
	for mid in PREFERRED:
		try:
			print("Trying:", mid)
			r = client.chat.completions.create(
				model=mid,
				messages=[{"role": "user", "content": "Reply with: ok"}],
				temperature=0.1,
			)
			print("OK:", r.choices[0].message.content)
			return 0
		except Exception as e:
			print("Failed:", mid, type(e).__name__, str(e)[:200])
	print("No preferred models succeeded.")
	return 1


if __name__ == "__main__":
	exit(main())
