"""设备管理器状态调试脚本"""

import requests
import json

def debug_device_manager_state():
    """调试设备管理器状态"""
    
    print("=== 设备管理器状态调试 ===")
    
    # 1. 先连接设备
    print("\n1. 连接设备 truck1...")
    try:
        response = requests.post('http://localhost:8001/api/device/connect', 
                               json={"deviceName": "truck1"})
        print(f"连接响应: {response.status_code}")
        print(f"连接结果: {response.json()}")
    except Exception as e:
        print(f"连接出错: {e}")
        return
    
    # 2. 检查设备状态
    print("\n2. 检查设备状态...")
    try:
        response = requests.get('http://localhost:8001/api/devices/status')
        if response.status_code == 200:
            status_data = response.json()
            print("设备状态详情:")
            print(f"  选中设备: {status_data['data']['selected_device']}")
            print(f"  已连接设备数: {status_data['data']['connected_count']}")
            print(f"  控制权获取数: {status_data['data']['control_acquired_count']}")
            print("  设备列表:")
            for device in status_data['data']['devices']:
                print(f"    {device['name']}: 连接={device['connected']}, 选中={device['selected']}")
        else:
            print(f"获取状态失败: {response.status_code}")
    except Exception as e:
        print(f"检查状态出错: {e}")
    
    # 3. 再次尝试选择设备
    print("\n3. 再次尝试选择设备...")
    try:
        response = requests.post('http://localhost:8001/api/device/select', 
                               json={"deviceName": "truck1"})
        print(f"选择响应: {response.status_code}")
        print(f"选择结果: {response.json()}")
    except Exception as e:
        print(f"选择出错: {e}")
    
    # 4. 最终状态检查
    print("\n4. 最终状态检查...")
    try:
        response = requests.get('http://localhost:8001/api/devices/status')
        if response.status_code == 200:
            status_data = response.json()
            print("最终设备状态:")
            print(f"  选中设备: {status_data['data']['selected_device']}")
            print(f"  已连接设备数: {status_data['data']['connected_count']}")
    except Exception as e:
        print(f"最终检查出错: {e}")

if __name__ == "__main__":
    debug_device_manager_state()