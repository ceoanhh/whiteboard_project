import asyncio
import json
import websockets

async def simulate_client(client_id: int):
    uri = f"ws://127.0.0.1:8000/ws/demo-room/tester_{client_id}"
    async with websockets.connect(uri) as websocket:
        # Nhận tin nhắn ban đầu (replay)
        try:
            msg = await asyncio.wait_for(websocket.recv(), timeout=1.0)
        except asyncio.TimeoutError:
            pass

        # Giả lập gửi 1 nét vẽ
        stroke = {
            "type": "stroke_completed",
            "room_id": "demo-room",
            "user_id": f"tester_{client_id}",
            "color": "#00aa00",
            "width": 2,
            "points": [{"x": 10 * client_id, "y": 20}, {"x": 10 * client_id + 30, "y": 50}]
        }
        await websocket.send(json.dumps(stroke))
        await asyncio.sleep(0.5)

async def main():
    print("Bắt đầu mô phỏng 10 client kết nối cùng lúc...")
    tasks = [simulate_client(i) for i in range(10)]
    await asyncio.gather(*tasks)
    print("Hoàn thành test tải mô phỏng.")

if __name__ == "__main__":
    asyncio.run(main())