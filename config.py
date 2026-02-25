"""系统配置文件"""

from typing import Dict, List
from pydantic import BaseModel
from utils.config_loader import get_device_config

class DeviceConfig(BaseModel):
    """设备配置模型"""
    id: int
    name: str
    caption: str
    devtype: str
    ip: str
    req_port: int = 6555      # 指令下发端口
    state_port: int = 6556    # 状态接收端口
    image_port: int = 5559    # 图像接收端口
    modbus_port: int = 502    # Modbus端口
    enabled: bool = True

class AppConfig(BaseModel):
    """应用配置模型"""
    zmq_timeout: int = 3000
    websocket_ping_interval: int = 20
    websocket_ping_timeout: int = 20
    update_frequency: float = 0.1  # 状态更新频率(秒)
    image_update_frequency: float = 0.2  # 图像更新频率(秒)
    host: str = "0.0.0.0"
    port: int = 8000  # 与remote_ctrl_api保持一致
    websocket_port: int = 8000  # WebSocket端口与HTTP端口相同

# 默认设备配置
DEFAULT_DEVICES: List[DeviceConfig] = [
    DeviceConfig(
        id=1,
        name="truck1",
        caption="运输车1号",
        devtype="Truck",
        ip="192.168.10.251"
    ),
    DeviceConfig(
        id=2,
        name="truck2",
        caption="运输车2号",
        devtype="Truck",
        ip="192.168.10.57"
    ),
    DeviceConfig(
        id=3,
        name="excavator1",
        caption="挖掘机1号",
        devtype="Excavator",
        ip="192.168.10.254"
    ),
    DeviceConfig(
        id=4,
        name="bulldozer1",
        caption="推土机1号",
        devtype="Bulldozer",
        ip="192.168.10.250"
    )
]

# 应用配置
APP_CONFIG = AppConfig()

# 设备ID到名称的映射
DEVICE_ID_MAPPING: Dict[int, str] = {
    device.id: device.name for device in DEFAULT_DEVICES
}

# 配置加载器将在需要时延迟初始化
_CONFIG_LOADER = None

def get_config_loader():
    """获取配置加载器实例（延迟初始化）"""
    global _CONFIG_LOADER
    if _CONFIG_LOADER is None:
        _CONFIG_LOADER = get_device_config()
    return _CONFIG_LOADER