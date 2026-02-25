"""主动请求设备状态测试"""

import zmq
import json
import time

def request_device_status():
    """主动请求设备状态"""
    print("=== 主动请求设备状态测试 ===")
    
    context = zmq.Context()
    
    try:
        # 创建REQ socket
        print("1. 建立REQ连接...")
        req_socket = context.socket(zmq.REQ)
        req_socket.connect("tcp://192.168.10.251:6555")
        req_socket.setsockopt(zmq.RCVTIMEO, 3000)
        req_socket.setsockopt(zmq.SNDTIMEO, 3000)
        print("✓ REQ连接成功")
        
        # 创建SUB socket监听状态更新
        print("\n2. 建立SUB连接...")
        sub_socket = context.socket(zmq.SUB)
        sub_socket.connect("tcp://192.168.10.251:6556")
        sub_socket.setsockopt_string(zmq.SUBSCRIBE, "")
        sub_socket.setsockopt(zmq.RCVTIMEO, 1000)
        print("✓ SUB连接成功")
        
        # 发送状态查询命令
        print("\n3. 发送状态查询命令...")
        status_request = {
            "head_id": "Device",
            "msg_id": "QueryStatus",  # 假设的状态查询命令
            "result": 0,
            "serial": str(int(time.time() * 1000) % 100000),
            "src": "control_center",
            "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "token": "control_token",
            "version": "V1.0",
            "content": {}
        }
        
        req_socket.send_json(status_request)
        print("✓ 状态查询命令已发送")
        
        # 等待响应
        print("\n4. 等待设备响应...")
        try:
            response = req_socket.recv_json()
            print(f"✓ 收到REQ响应: {response}")
        except zmq.Again:
            print("✗ REQ超时无响应")
        
        # 监听状态更新推送
        print("\n5. 监听状态更新推送(持续10秒)...")
        start_time = time.time()
        updates_received = 0
        
        while time.time() - start_time < 10:
            try:
                message = sub_socket.recv_json(flags=zmq.NOBLOCK)
                updates_received += 1
                timestamp = time.strftime("%H:%M:%S")
                print(f"[{timestamp}] ✓ 收到状态更新 #{updates_received}: {message}")
            except zmq.Again:
                elapsed = int(time.time() - start_time)
                if elapsed % 2 == 0:  # 每2秒显示一次
                    print(f"  等待状态更新... ({elapsed}s)")
                time.sleep(0.1)
                continue
        
        print(f"\n=== 测试结果 ===")
        print(f"收到状态更新数量: {updates_received}")
        
        if updates_received > 0:
            print("✓ 设备能够发送状态数据")
            print("建议: 检查后端订阅逻辑是否正确")
        else:
            print("✗ 设备未发送状态数据")
            print("可能原因:")
            print("1. 设备需要特定触发条件才发送状态")
            print("2. 需要先发送控制命令激活数据推送")
            print("3. 设备配置问题")
            
    except Exception as e:
        print(f"✗ 测试过程中出错: {e}")
    finally:
        context.term()
        print("=== 测试完成 ===")

if __name__ == "__main__":
    request_device_status()