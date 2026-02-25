"""WebSocket推送问题诊断脚本"""

import asyncio
import websockets
import json

async def diagnose_websocket_push():
    """诊断WebSocket推送问题"""
    
    print("=== WebSocket推送问题诊断 ===")
    
    # 1. 测试WebSocket连接基础功能
    print("\n1. 测试WebSocket基础连接...")
    try:
        async with websockets.connect("ws://localhost:8001/ws/device-state") as websocket:
            print("✓ 状态WebSocket连接成功")
            
            # 发送订阅消息
            subscribe_msg = {"type": "subscribe", "device": "truck1"}
            await websocket.send(json.dumps(subscribe_msg))
            print("✓ 发送订阅消息")
            
            # 接收确认消息
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=3.0)
                response_data = json.loads(response)
                print(f"✓ 收到确认消息: {response_data}")
            except asyncio.TimeoutError:
                print("✗ 超时未收到确认消息")
                return
                
    except Exception as e:
        print(f"✗ WebSocket连接失败: {e}")
        return
    
    # 2. 检查是否有后台推送
    print("\n2. 监听后台推送消息(等待10秒)...")
    push_received = False
    
    try:
        async with websockets.connect("ws://localhost:8001/ws/device-state") as websocket:
            # 订阅设备
            await websocket.send(json.dumps({"type": "subscribe", "device": "truck1"}))
            await websocket.recv()  # 忽略确认消息
            
            # 监听推送消息
            for i in range(10):
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                    message_data = json.loads(message)
                    print(f"✓ 第{i+1}秒收到推送: {message_data.get('type', 'unknown')}")
                    push_received = True
                except asyncio.TimeoutError:
                    print(f"  第{i+1}秒: 无推送")
                    continue
                    
    except Exception as e:
        print(f"✗ 监听过程出错: {e}")
    
    # 3. 输出诊断结果
    print(f"\n=== 诊断结果 ===")
    if push_received:
        print("✓ WebSocket推送功能正常")
    else:
        print("✗ WebSocket推送功能异常")
        print("\n可能的原因:")
        print("1. 设备未连接 - 请先调用 /api/device/connect")
        print("2. 设备未选中 - 请先调用 /api/device/select") 
        print("3. 后台任务未生成数据 - 检查设备管理器状态")
        print("4. ZMQ通信问题 - 检查网络连接")

if __name__ == "__main__":
    asyncio.run(diagnose_websocket_push())