import json
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = "sqlite:///./whiteboard.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class StrokeModel(Base):
    __tablename__ = "strokes"

    id = Column(Integer, primary_key=True, index=True)
    stroke_id = Column(String(100), unique=True, index=True, nullable=False)
    room_id = Column(String(50), index=True, nullable=False)
    user_id = Column(String(50), nullable=False)
    color = Column(String(20), nullable=False)
    width = Column(Integer, default=3)
    points_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

def save_stroke_to_db(room_id: str, user_id: str, stroke_id: str, color: str, width: int, points: list):
    db = SessionLocal()
    try:
        stroke = StrokeModel(
            stroke_id=stroke_id,
            room_id=room_id,
            user_id=user_id,
            color=color,
            width=width,
            points_json=json.dumps(points)
        )
        db.add(stroke)
        db.commit()
    finally:
        db.close()

def delete_stroke_from_db(stroke_id: str):
    db = SessionLocal()
    try:
        db.query(StrokeModel).filter(StrokeModel.stroke_id == stroke_id).delete()
        db.commit()
    finally:
        db.close()

def delete_user_strokes_from_db(room_id: str, user_id: str):
    db = SessionLocal()
    try:
        db.query(StrokeModel).filter(
            StrokeModel.room_id == room_id,
            StrokeModel.user_id == user_id
        ).delete()
        db.commit()
    finally:
        db.close()

def clear_room_db(room_id: str):
    db = SessionLocal()
    try:
        db.query(StrokeModel).filter(StrokeModel.room_id == room_id).delete()
        db.commit()
    finally:
        db.close()

def load_room_history_from_db(room_id: str) -> list:
    db = SessionLocal()
    try:
        records = db.query(StrokeModel).filter(StrokeModel.room_id == room_id).order_by(StrokeModel.id.asc()).all()
        history = []
        for r in records:
            history.append({
                "stroke_id": r.stroke_id,
                "room_id": r.room_id,
                "user_id": r.user_id,
                "color": r.color,
                "width": r.width,
                "points": json.loads(r.points_json)
            })
        return history
    finally:
        db.close()