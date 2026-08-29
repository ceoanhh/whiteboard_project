from typing import Dict, List
from backend.database import (
    load_room_history_from_db, 
    save_stroke_to_db, 
    delete_stroke_from_db,
    delete_user_strokes_from_db,
    clear_room_db
)

class CanvasState:
    def __init__(self):
        # room_id -> List các stroke dict
        self.rooms_history: Dict[str, List[dict]] = {}

    def get_room_history(self, room_id: str) -> List[dict]:
        if room_id not in self.rooms_history:
            self.rooms_history[room_id] = load_room_history_from_db(room_id)
        return self.rooms_history[room_id]

    def add_stroke(self, room_id: str, stroke_data: dict):
        if room_id not in self.rooms_history:
            self.rooms_history[room_id] = []
        self.rooms_history[room_id].append(stroke_data)
        
        save_stroke_to_db(
            room_id=room_id,
            user_id=stroke_data.get("user_id", "anon"),
            stroke_id=stroke_data.get("stroke_id"),
            color=stroke_data.get("color", "#000000"),
            width=stroke_data.get("width", 3),
            points=stroke_data.get("points", [])
        )

    def delete_stroke(self, room_id: str, stroke_id: str, user_id: str) -> bool:
        """Chỉ cho phép xóa nét vẽ nếu thuộc chính user đó"""
        history = self.get_room_history(room_id)
        for i, stroke in enumerate(history):
            if stroke.get("stroke_id") == stroke_id:
                if stroke.get("user_id") == user_id:
                    history.pop(i)
                    delete_stroke_from_db(stroke_id)
                    return True
                return False
        return False

    def remove_user_data(self, room_id: str, user_id: str):
        """Xóa toàn bộ dữ liệu của 1 user khi họ rời phòng"""
        if room_id in self.rooms_history:
            self.rooms_history[room_id] = [
                s for s in self.rooms_history[room_id] if s.get("user_id") != user_id
            ]
        delete_user_strokes_from_db(room_id, user_id)

    def clear_all(self, room_id: str):
        self.rooms_history[room_id] = []
        clear_room_db(room_id)