"""设备管理器 - 核心业务逻辑"""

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

logger = logging.getLogger(__name__)

class DeviceManager:
    """设备管理器"""
    
    def __init__(self):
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
    
    def reload_devices_from_config(self):
        """重新从配置文件加载设备（用于配置热更新）"""
        old_devices = set(self.devices.keys())
        self.devices = self._load_devices_from_config()
        new_devices = set(self.devices.keys())
        
        # 处理设备变更
        removed_devices = old_devices - new_devices
        added_devices = new_devices - old_devices
        
        # 断开已移除的设备
        for device_name in removed_devices:
            if device_name in self.connected_devices:
                asyncio.create_task(self.disconnect_device(device_name))
            if device_name in self.device_states:
                del self.device_states[device_name]
            if device_name in self.control_acquired:
                del self.control_acquired[device_name]
        
        # 初始化新增的设备状态
        for device_name in added_devices:
            self.device_states[device_name] = DeviceState(
                device_name=device_name,
                devtype=self.devices[device_name].devtype,
                device_id=self.devices[device_name].id
            )
            self.control_acquired[device_name] = False
        
        logger.info(f"设备配置已更新: 新增{len(added_devices)}台, 移除{len(removed_devices)}台")
    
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
    
    async def disconnect_device(self, device_name: str) -> dict:
        """断开设备连接"""
        if device_name not in self.connected_devices:
            return {"status": "error", "message": f"设备未连接: {device_name}"}
        
        # 释放控制权
        if self.control_acquired.get(device_name, False):
            await self.release_control(device_name)
        
        # 断开ZMQ连接
        zmq_communicator.disconnect_device(device_name)
        
        # 断开Modbus连接
        await modbus_controller.disconnect_device(device_name)
        
        # 更新状态
        self.connected_devices.discard(device_name)
        if self.selected_device == device_name:
            self.selected_device = None
        self.control_acquired[device_name] = False
        
        logger.info(f"设备断开连接: {device_name}")
        return {"status": "success", "message": f"设备已断开: {device_name}"}
    
    def select_device(self, device_name: str) -> dict:
        """选择设备"""
        if device_name not in self.connected_devices:
            return {"status": "error", "message": f"设备未连接: {device_name}"}
        
        self.selected_device = device_name
        logger.info(f"已选择设备: {device_name}")
        return {"status": "success", "message": f"已选择设备: {device_name}"}
    
    async def acquire_control(self, device_name: str) -> dict:
        """获取控制权"""
        if device_name not in self.connected_devices:
            return {"status": "error", "message": f"设备未连接: {device_name}"}
        
        # 发送控制权获取指令
        result = zmq_communicator.send_command(device_name, "ACQUIRE_CONTROL")
        if result["status"] == "success":
            self.control_acquired[device_name] = True
            # 更新设备状态
            if device_name in self.device_states:
                self.device_states[device_name].ctrl_permission = "RMT"
            
            logger.info(f"获取控制权成功: {device_name}")
            return {"status": "success", "message": f"控制权获取成功: {device_name}"}
        else:
            return {"status": "error", "message": f"控制权获取失败: {result.get('message', '未知错误')}"}
    
    async def release_control(self, device_name: str) -> dict:
        """释放控制权"""
        if device_name not in self.connected_devices:
            return {"status": "error", "message": f"设备未连接: {device_name}"}
        
        # 发送控制权释放指令
        result = zmq_communicator.send_command(device_name, "RELEASE_CONTROL")
        if result["status"] == "success":
            self.control_acquired[device_name] = False
            # 更新设备状态
            if device_name in self.device_states:
                self.device_states[device_name].ctrl_permission = "NONE"
            
            logger.info(f"释放控制权成功: {device_name}")
            return {"status": "success", "message": f"控制权释放成功: {device_name}"}
        else:
            return {"status": "error", "message": f"控制权释放失败: {result.get('message', '未知错误')}"}
    
    def is_device_connected(self, device_name: str) -> bool:
        """检查设备是否已连接"""
        return device_name in self.connected_devices
    
    def is_control_acquired(self, device_name: str) -> bool:
        """检查是否已获取控制权"""
        return self.control_acquired.get(device_name, False)
    
    def get_device_state(self, device_name: str) -> Optional[DeviceState]:
        """获取设备状态"""
        return self.device_states.get(device_name)
    
    def update_device_state(self, device_name: str, state_data: Dict[str, Any]):
        """更新设备状态"""
        if device_name in self.device_states:
            # 更新状态字段
            for key, value in state_data.items():
                if hasattr(self.device_states[device_name], key):
                    setattr(self.device_states[device_name], key, value)
    
    async def periodic_state_update(self):
        """周期性状态更新任务"""
        logger.info("状态更新任务已启动")
        while True:
            try:
                for device_name in self.connected_devices:
                    # 接收状态更新
                    state_update = zmq_communicator.receive_state_updates(device_name)
                    if state_update:
                        self.update_device_state(device_name, state_update)
                        logger.debug(f"收到设备状态更新: {device_name}")
                
                await asyncio.sleep(0.1)  # 100ms更新间隔
            except Exception as e:
                logger.error(f"状态更新任务错误: {e}")
                await asyncio.sleep(1)

# 全局实例
device_manager = DeviceManager()