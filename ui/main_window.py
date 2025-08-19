from __future__ import annotations

import threading
import traceback
from typing import Callable, Optional

from PyQt6.QtCore import pyqtSignal, QObject, QThread
from PyQt6.QtWidgets import (
	QApplication,
	QMainWindow,
	QVBoxLayout,
	QHBoxLayout,
	QWidget,
	QPushButton,
	QPlainTextEdit,
	QLabel,
)

from agent.session import SessionLogger
from agent.interview_flow import InterviewFlow


class InterviewWorker(QObject):
	progress = pyqtSignal(str)
	finished = pyqtSignal(str)
	error = pyqtSignal(str)

	def __init__(self) -> None:
		super().__init__()
		self._stop_flag = threading.Event()
		self.session: Optional[SessionLogger] = None

	def stop(self) -> None:
		self._stop_flag.set()

	def run(self) -> None:
		try:
			self.session = SessionLogger()
			flow = InterviewFlow(self.session)
			# Hook simple progress updates by monkey-patching speak to also emit
			from agent import tts as _tts
			_orig_speak = _tts.speak

			def _s(text: str) -> None:
				self.progress.emit(f"Agent: {text}")
				_orig_speak(text)

			_tts.speak = _s  # type: ignore
			try:
				flow.run()
			finally:
				_tts.speak = _orig_speak  # type: ignore
			path = self.session.save()
			self.finished.emit(path)
		except Exception:
			self.error.emit(traceback.format_exc())


class MainWindow(QMainWindow):
	def __init__(self) -> None:
		super().__init__()
		self.setWindowTitle("Voice Interview Agent")
		self.resize(700, 500)

		self.status_label = QLabel("Idle")
		self.log = QPlainTextEdit()
		self.log.setReadOnly(True)

		self.start_btn = QPushButton("Start Interview")
		self.stop_btn = QPushButton("Stop")
		self.stop_btn.setEnabled(False)

		btns = QHBoxLayout()
		btns.addWidget(self.start_btn)
		btns.addWidget(self.stop_btn)

		layout = QVBoxLayout()
		layout.addWidget(self.status_label)
		layout.addLayout(btns)
		layout.addWidget(self.log)

		central = QWidget()
		central.setLayout(layout)
		self.setCentralWidget(central)

		self.thread: Optional[QThread] = None
		self.worker: Optional[InterviewWorker] = None

		self.start_btn.clicked.connect(self.on_start)
		self.stop_btn.clicked.connect(self.on_stop)

	def append(self, line: str) -> None:
		self.log.appendPlainText(line)

	def on_start(self) -> None:
		if self.thread is not None:
			return
		self.append("Starting interview...")
		self.status_label.setText("Running")
		self.start_btn.setEnabled(False)
		self.stop_btn.setEnabled(True)

		self.thread = QThread()
		self.worker = InterviewWorker()
		self.worker.moveToThread(self.thread)
		self.thread.started.connect(self.worker.run)
		self.worker.progress.connect(self.append)
		self.worker.finished.connect(self.on_finished)
		self.worker.error.connect(self.on_error)
		self.thread.start()

	def on_stop(self) -> None:
		if self.worker:
			self.worker.stop()
		self.append("Stop requested.")
		self.status_label.setText("Stopping...")

	def on_finished(self, path: str) -> None:
		self.append(f"Saved session: {path}")
		self.status_label.setText("Idle")
		self.start_btn.setEnabled(True)
		self.stop_btn.setEnabled(False)
		if self.thread:
			self.thread.quit()
			self.thread.wait()
			self.thread = None
			self.worker = None

	def on_error(self, trace: str) -> None:
		self.append("Error:\n" + trace)
		self.status_label.setText("Error")
		self.start_btn.setEnabled(True)
		self.stop_btn.setEnabled(False)
		if self.thread:
			self.thread.quit()
			self.thread.wait()
			self.thread = None
			self.worker = None
