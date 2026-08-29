import json
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.manager import ConnectionManager
from backend.state import CanvasState

app = FastAPI(title="Collaborative Whiteboard")

manager = ConnectionManager()
canvas_state = CanvasState()

app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/")
async def get_index():
    return FileResponse("frontend/index.html")

async def run_vote_timer(room_id: str):
    """Timer đếm ngược 30 giây cho phiên Vote Xóa Tất Cả"""
    await asyncio.sleep(30)
    vote = manager.active_votes.get(room_id)
    if not vote or not vote["active"]:
        return

    vote["active"] = False
    yes_count = len(vote["yes"])
    no_count = len(vote["no"])

    # Điều kiện: số vote YES nhiều hơn NO
    if yes_count > no_count:
        canvas_state.clear_all(room_id)
        await manager.broadcast_to_room(room_id, {
            "type": "vote_result",
            "passed": True,
            "message": f"Biểu quyết thông qua ({yes_count} Đồng ý vs {no_count} Không). Bảng đã được xóa sạch!"
        })
        await manager.broadcast_to_room(room_id, {
            "type": "sync_all",
            "strokes": []
        })
    else:
        await manager.broadcast_to_room(room_id, {
            "type": "vote_result",
            "passed": False,
            "message": f"Biểu quyết thất bại ({yes_count} Đồng ý vs {no_count} Không). Giữ nguyên bảng vẽ."
        })
    del manager.active_votes[room_id]

@app.websocket("/ws/{room_id}/{user_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: str, user_id: str):
    await manager.connect(room_id, user_id, websocket)
    try:
        # 1. Gửi toàn bộ lịch sử nét vẽ hiện có
        history = canvas_state.get_room_history(room_id)
        await websocket.send_text(json.dumps({
            "type": "sync_all",
            "strokes": history
        }))

        # 2. Báo có user mới tham gia
        await manager.broadcast_to_room(
            room_id,
            {"type": "user_status", "user_id": user_id, "action": "joined"},
            exclude=websocket
        )

        # 3. Lắng nghe các event từ Client
        while True:
            raw_data = await websocket.receive_text()
            data = json.loads(raw_data)
            msg_type = data.get("type")

            if msg_type == "drawing_point":
                # Realtime preview nét vẽ
                await manager.broadcast_to_room(room_id, data, exclude=websocket)

            elif msg_type == "stroke_completed":
                # Lưu nét vẽ mới
                canvas_state.add_stroke(room_id, data)
                await manager.broadcast_to_room(room_id, data, exclude=websocket)

            elif msg_type == "delete_stroke":
                # Yêu cầu xóa 1 nét vẽ cụ thể
                stroke_id = data.get("stroke_id")
                if canvas_state.delete_stroke(room_id, stroke_id, user_id):
                    # Broadcast để tất cả vẽ lại bảng (đã bỏ nét này)
                    await manager.broadcast_to_room(room_id, {
                        "type": "stroke_deleted",
                        "stroke_id": stroke_id
                    })

            elif msg_type == "start_clear_vote":
                # Khởi tạo phiên vote nếu chưa có
                if room_id not in manager.active_votes:
                    manager.active_votes[room_id] = {
                        "active": True,
                        "initiator": user_id,
                        "yes": set([user_id]), # Người bấm mặc định là YES
                        "no": set()
                    }
                    await manager.broadcast_to_room(room_id, {
                        "type": "vote_started",
                        "initiator": user_id,
                        "duration": 30
                    })
                    asyncio.create_task(run_vote_timer(room_id))

            elif msg_type == "submit_vote":
                # Nhận phiếu vote từ client
                vote = manager.active_votes.get(room_id)
                if vote and vote["active"]:
                    choice = data.get("choice")
                    if choice == "yes":
                        vote["yes"].add(user_id)
                    else:
                        vote["no"].add(user_id)

    except WebSocketDisconnect:
        manager.disconnect(room_id, websocket)
        
        # 4. Khi User thoát: Xóa toàn bộ dữ liệu của User này
        canvas_state.remove_user_data(room_id, user_id)
        
        # Broadcast bảng mới đã lọc bỏ nét vẽ của user vừa thoát
        updated_history = canvas_state.get_room_history(room_id)
        await manager.broadcast_to_room(room_id, {
            "type": "sync_all",
            "strokes": updated_history
        })
        await manager.broadcast_to_room(room_id, {
            "type": "user_status",
            "user_id": user_id,
            "action": "left_and_purged"
        })