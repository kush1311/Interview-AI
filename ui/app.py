from __future__ import annotations

import os
import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

try:
	from dotenv import load_dotenv
except Exception:
	def load_dotenv() -> None:
		return None

from .main_window import MainWindow


def main() -> int:
	load_dotenv()
	app = QApplication(sys.argv)
	missing = []
	if not os.getenv("OPENAI_API_KEY"):
		missing.append("OPENAI_API_KEY")
	if not os.getenv("GROQ_API_KEY"):
		missing.append("GROQ_API_KEY")
	if missing:
		QMessageBox.critical(None, "Missing API Keys", f"Please set: {', '.join(missing)} in your environment.")
		return 1
	win = MainWindow()
	win.show()
	return app.exec()


if __name__ == "__main__":
	sys.exit(main())
