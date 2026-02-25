"""设备网络连接诊断工具"""

import socket
import time
import zmq
from config import DeviceConfig

def test_tcp_connection(host, port, timeout=3):
    """测试TCP连接"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except Exception as e:
        print(f"  TCP连接测试失败 {host}:{port} - {e}")
        return False

def test_zmq_connection(device_config):
    """测试ZMQ连接"""
    context = zmq.Context()
    try:
        # 测试REQ socket
        print(f"  测试REQ socket连接 ({device_config.ip}:{device_config.req_port})")
        req_socket = context.socket(zmq.REQ)
        req_socket.setsockopt(zmq.RCVTIMEO, 2000)
        req_socket.setsockopt(zmq.SNDTIMEO, 2000)
        req_socket.connect(f"tcp://{device_config.ip}:{device_config.req_port}")
        
        # 发送简单测试消息
        test_msg = {"msg_id": "TEST", "content": {}}
        req_socket.send_json(test_msg)
        
        try:
            response = req_socket.recv_json()
            print(f"    ✓ REQ连接成功，收到响应: {response}")
            success_req = True
        except zmq.Again:
            print(f"    ✓ REQ连接成功（无响应）")
            success_req = True
        except Exception as e:
            print(f"    ✗ REQ连接失败: {e}")
            success_req = False
        
        req_socket.close()
        
        # 测试SUB socket
        print(f"  测试SUB socket连接 ({device_config.ip}:{device_config.state_port})")
        sub_socket = context.socket(zmq.SUB)
        sub_socket.setsockopt(zmq.RCVTIMEO, 1000)
        sub_socket.connect(f"tcp://{device_config.ip}:{device_config.state_port}")
        sub_socket.setsockopt_string(zmq.SUBSCRIBE, "")
        
        # 尝试接收消息
        try:
            message = sub_socket.recv_json(flags=zmq.NOBLOCK)
            print(f"    ✓ SUB连接成功，收到初始消息: {message}")
            success_sub = True
        except zmq.Again:
            print(f"    ✓ SUB连接成功（无初始消息）")
            success_sub = True
        except Exception as e:
            print(f"    ✗ SUB连接失败: {e}")
            success_sub = False
        
        sub_socket.close()
        
        return success_req and success_sub
        
    except Exception as e:
        print(f"  ZMQ连接测试失败: {e}")
        return False
    finally:
        context.term()

def diagnose_device_connection():
    """诊断设备连接"""
    print("=== 设备网络连接诊断 ===")
    
    # 设备配置
    device = DeviceConfig(
        name="truck1",
        id=1,
        caption="运输车1号",
        devtype="Truck",
        ip="192.168.10.251",
        req_port=6555,
        state_port=6556,
        image_port=5559,
        modbus_port=502
    )
    
    print(f"设备信息: {device.name} ({device.ip})")
    print(f"端口配置: REQ={device.req_port}, STATE={device.state_port}, IMAGE={device.image_port}")
    
    # 1. 基础网络测试
    print("\n1. 基础网络连通性测试...")
    ping_result = test_tcp_connection(device.ip, 22, 1) or test_tcp_connection(device.ip, 80, 1)
    print(f"  基础网络: {'✓ 可达' if ping_result else '? 无法确定'}")
    
    # 2. 端口连通性测试
    print("\n2. 关键端口连通性测试...")
    ports = [device.req_port, device.state_port, device.image_port, device.modbus_port]
    port_results = {}
    
    for port in ports:
        result = test_tcp_connection(device.ip, port, 2)
        port_results[port] = result
        status = "✓ 开放" if result else "✗ 关闭"
        print(f"  端口 {port}: {status}")
    
    # 3. ZMQ连接测试
    print("\n3. ZMQ协议连接测试...")
    if port_results[device.req_port] and port_results[device.state_port]:
        zmq_result = test_zmq_connection(device)
        print(f"  ZMQ连接: {'✓ 成功' if zmq_result else '✗ 失败'}")
    else:
        print("  ZMQ连接: ✗ 跳过（基础端口不可达）")
        zmq_result = False
    
    # 4. 综合诊断结果
    print("\n=== 诊断结果 ===")
    open_ports = sum(1 for result in port_results.values() if result)
    print(f"开放端口: {open_ports}/{len(ports)}")
    
    if open_ports >= 2 and zmq_result:
        print("✓ 设备连接正常，应该能够产生数据")
        print("建议: 检查设备是否正在运行并发送状态数据")
    elif open_ports >= 1:
        print("⚠ 设备部分连接，可能存在配置问题")
        print("建议: 检查设备服务是否正常启动")
    else:
        print("✗ 设备无法连接")
        print("建议: 检查网络配置和设备电源状态")
    
    print("\n可能的解决方案:")
    print("1. 确认设备电源已开启")
    print("2. 确认设备网络配置正确")
    print("3. 确认设备服务程序正在运行")
    print("4. 检查防火墙设置")
    print("5. 验证端口配置是否匹配")

if __name__ == "__main__":
    diagnose_device_connection()