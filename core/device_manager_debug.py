"""验证代码执行的简单测试"""

# 在文件开头添加一个明显的打印语句
print("=== 设备管理器模块已加载 ===")

import asyncio
import json
import time
import logging
from typing import Dict, Set, Optional, Any
from models.device_models import DeviceState
from config import DeviceConfig
from utils.config_loader import get_device_config
from core.zmq_communicator import zmq_communicator
from core.modbus_controller import modbus_controller
from utils.config_loader import get_device_config
from websocket.connection_manager import state_manager

logger = logging.getLogger(__name__)

class DeviceManager:
    """设备管理器"""
    
    def __init__(self):
        print("=== DeviceManager构造函数被调用 ===")
        # 从配置文件加载设备信息
        self.config_loader = get_device_config()
        self.devices: Dict[str, DeviceConfig] = self._load_devices_from_config()
        self.device_states: Dict[str, DeviceState] = {}
        self.connected_devices: Set[str] = set()
        self.selected_device: Optional[str] = None
        self.control_acquired: Dict[str, bool] = {}
        
        # 初始化设备状态
        for device_name in self.devices:
            self.device_states[device_name] = DeviceState(
                device_name=device_name,
                devtype=self.devices[device_name].devtype,
                device_id=self.devices[device_name].id
            )
            self.control_acquired[device_name] = False
    
    def _load_devices_from_config(self) -> Dict[str, DeviceConfig]:
        """从配置文件加载设备配置"""
        devices_dict = {}
        config_devices = self.config_loader.get_all_devices()
        
        for device_config in config_devices:
            device_info = device_config['device_info']
            ports = device_config['ports']
            
            # 创建DeviceConfig对象
            device = DeviceConfig(
                name=device_config['name'],
                id=device_info['id'],
                caption=device_info['caption'],
                devtype=device_info['devtype'],
                ip=device_info['ip'],
                req_port=ports['req_port'],
                state_port=ports['state_port'],
                image_port=ports['image_port'],
                modbus_port=502  # 默认Modbus端口
            )
            devices_dict[device.name] = device
            
        logger.info(f"从配置文件加载了 {len(devices_dict)} 台设备")
        return devices_dict
    
    def get_device_list(self) -> list:
        """获取设备列表"""
        return [
            {
                "id": device.id,
                "name": device.name,
                "caption": device.caption,
                "devtype": device.devtype,
                "ip": device.ip,
                "connected": device.name in self.connected_devices,
                "selected": device.name == self.selected_device,
                "control_acquired": self.control_acquired.get(device.name, False)
            }
            for device in self.devices.values()
        ]
    
    async def connect_device(self, device_name: str) -> dict:
        """连接设备"""
        print(f"=== connect_device被调用: {device_name} ===")
        logger.info(f"开始连接设备: {device_name}")
        
        if device_name not in self.devices:
            logger.warning(f"设备不存在: {device_name}")
            return {"status": "error", "message": f"设备不存在: {device_name}"}
        
        if device_name in self.connected_devices:
            logger.info(f"设备已连接: {device_name}")
            return {"status": "success", "message": f"设备已连接: {device_name}"}
        
        device = self.devices[device_name]
        logger.info(f"设备信息: {device.name} - {device.ip}:{device.req_port}")
        
        # 建立ZMQ连接
        logger.info(f"开始ZMQ连接: {device_name}")
        zmq_success = zmq_communicator.connect_device(device)
        logger.info(f"ZMQ连接结果: {zmq_success}")
        
        if not zmq_success:
            logger.error(f"ZMQ连接失败: {device_name}")
            return {"status": "error", "message": f"ZMQ连接失败: {device_name}"}
        
        # 建立Modbus连接
        logger.info(f"开始Modbus连接: {device_name}")
        modbus_success = await modbus_controller.connect_device(device)
        logger.info(f"Modbus连接结果: {modbus_success}")
        
        if not modbus_success:
            logger.warning(f"Modbus连接失败: {device_name}")
            # Modbus连接失败不影响整体连接
        
        # 更新连接状态
        logger.info(f"更新连接状态: {device_name}")
        self.connected_devices.add(device_name)
        self.selected_device = device_name  # 自动选中刚连接的设备
        
        logger.info(f"设备连接成功: {device_name}, 当前连接设备: {list(self.connected_devices)}")
        return {
            "status": "success", 
            "message": f"设备连接成功: {device_name}",
            "device_info": {
                "name": device_name,
                "ip": device.ip,
                "ports": {
                    "req": device.req_port,
                    "state": device.state_port,
                    "image": device.image_port,
                    "modbus": device.modbus_port
                }
            }
        }
    
    async def periodic_state_update(self):
        """周期性状态更新任务"""
        logger.info("状态更新任务已启动")
        iteration_count = 0
        while True:
            try:
                iteration_count += 1
                logger.debug(f"状态更新任务第{iteration_count}次循环, 连接设备: {list(self.connected_devices)}")
                
                for device_name in self.connected_devices:
                    logger.debug(f"检查设备 {device_name} 的状态更新")
                    # 接收状态更新
                    state_update = zmq_communicator.receive_state_updates(device_name)
                    if state_update:
                        self.update_device_state(device_name, state_update)
                        logger.info(f"收到设备状态更新: {device_name} - {state_update}")
                        
                        # 通过WebSocket广播状态更新
                        try:
                            state_message = {
                                "type": "device_state_update",
                                "device_name": device_name,
                                "timestamp": time.time(),
                                "data": state_update
                            }
                            await state_manager.broadcast_to_device_subscribers(
                                device_name, 
                                json.dumps(state_message, ensure_ascii=False)
                            )
                            logger.debug(f"已通过WebSocket广播设备 {device_name} 状态更新")
                        except Exception as broadcast_error:
                            logger.error(f"WebSocket广播失败: {broadcast_error}")
                    else:
                        logger.debug(f"设备 {device_name} 无状态更新")
                
                await asyncio.sleep(0.1)  # 100ms更新间隔
            except Exception as e:
                logger.error(f"状态更新任务错误: {e}")
                await asyncio.sleep(1)
    
    def update_device_state(self, device_name: str, state_data: Dict[str, Any]):
        """更新设备状态"""
        if device_name in self.device_states:
            # 更新状态字段
            for key, value in state_data.items():
                if hasattr(self.device_states[device_name], key):
                    setattr(self.device_states[device_name], key, value)

# 全局实例
print("=== 创建全局device_manager实例 ===")
device_manager = DeviceManager()
print("=== 全局device_manager实例创建完成 ===")