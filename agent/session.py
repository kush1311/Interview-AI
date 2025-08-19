from __future__ import annotations

import json
import csv
import os
import time
from dataclasses import dataclass, asdict
from typing import List, Dict, Any


@dataclass
class Turn:
    role: str  # 'agent' or 'user'
    text: str
    ts: float


class SessionLogger:
    def __init__(self) -> None:
        self.session_id = int(time.time())
        self.started_at = time.time()
        self.turns: List[Turn] = []
        self.summary: Dict[str, Any] | None = None

    def log_agent(self, text: str) -> None:
        self.turns.append(Turn(role="agent", text=text, ts=time.time()))

    def log_user(self, text: str) -> None:
        self.turns.append(Turn(role="user", text=text, ts=time.time()))

    def transcript(self) -> str:
        lines = []
        for t in self.turns:
            who = "Agent" if t.role == "agent" else "User"
            lines.append(f"{who}: {t.text}")
        return "\n".join(lines)

    def save_as_csv(self, base_dir: str = "data/sessions") -> str:
        """Save session data as CSV file"""
        os.makedirs(base_dir, exist_ok=True)
        csv_path = os.path.join(base_dir, f"session-{self.session_id}.csv")
        
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write session header
            writer.writerow(['Session Information'])
            writer.writerow(['Session ID', self.session_id])
            writer.writerow(['Started At', time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(self.started_at))])
            writer.writerow(['Ended At', time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time()))])
            writer.writerow([])  # Empty row for separation
            
            # Write conversation header
            writer.writerow(['Conversation Log'])
            writer.writerow(['Turn', 'Role', 'Text', 'Timestamp'])
            
            # Write each turn with turn number
            for i, turn in enumerate(self.turns, 1):
                turn_time = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(turn.ts))
                writer.writerow([
                    i,
                    turn.role.title(),
                    turn.text,
                    turn_time
                ])
            
            # Write summary if available
            if self.summary:
                writer.writerow([])  # Empty row for separation
                writer.writerow(['Interview Summary'])
                
                # Handle different summary structures
                for key, value in self.summary.items():
                    if isinstance(value, dict):
                        writer.writerow([key.title()])
                        for sub_key, sub_value in value.items():
                            writer.writerow(['', sub_key.replace('_', ' ').title(), str(sub_value)])
                    elif isinstance(value, list):
                        writer.writerow([key.title()])
                        for i, item in enumerate(value, 1):
                            if isinstance(item, dict):
                                for sub_key, sub_value in item.items():
                                    writer.writerow(['', f"{i}. {sub_key.replace('_', ' ').title()}", str(sub_value)])
                            else:
                                writer.writerow(['', f"{i}.", str(item)])
                    else:
                        writer.writerow([key.replace('_', ' ').title(), str(value)])
        
        return csv_path

    def export_conversation_csv(self, base_dir: str = "data/sessions") -> str:
        """Export conversation data in a simple CSV format for analysis"""
        os.makedirs(base_dir, exist_ok=True)
        csv_path = os.path.join(base_dir, f"conversation-{self.session_id}.csv")
        
        with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write header for simple analysis format
            writer.writerow(['Turn', 'Role', 'Text', 'Timestamp', 'Session_ID'])
            
            # Write each turn
            for i, turn in enumerate(self.turns, 1):
                turn_time = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(turn.ts))
                writer.writerow([
                    i,
                    turn.role,
                    turn.text,
                    turn_time,
                    self.session_id
                ])
        
        return csv_path

    def save(self, base_dir: str = "data/sessions") -> str:
        """Save session data as both JSON and CSV files"""
        os.makedirs(base_dir, exist_ok=True)
        
        # Save as JSON (keep existing functionality)
        payload = {
            "session_id": self.session_id,
            "started_at": self.started_at,
            "ended_at": time.time(),
            "turns": [asdict(t) for t in self.turns],
            "summary": self.summary,
        }
        json_path = os.path.join(base_dir, f"session-{self.session_id}.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        
        # Also save as CSV
        csv_path = self.save_as_csv(base_dir)
        
        # Return both paths as a tuple, but maintain backward compatibility
        return json_path
