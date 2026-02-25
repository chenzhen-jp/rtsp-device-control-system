"""配置文件加载工具"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class ConfigLoader:
    """配置文件加载器"""
    
    def __init__(self, config_path: str = "config/device_info_config.json"):
        # 获取项目根目录
        project_root = Path(__file__).parent.parent
        self.config_path = project_root / config_path
        self.devices_config = []
        self._load_config()
    
    def _load_config(self) -> bool:
        """加载配置文件"""
        try:
            if not self.config_path.exists():
                logger.error(f"配置文件不存在: {self.config_path}")
                return False
            
            with open(self.config_path, 'r', encoding='utf-8') as file:
                self.devices_config = json.load(file)
            
            logger.info(f"成功加载配置文件，共 {len(self.devices_config)} 台设备")
            return True
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON解析错误: {e}")
            return False
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            return False
    
    def get_all_devices(self) -> List[Dict[str, Any]]:
        """获取所有设备配置"""
        return self.devices_config
    
    def get_device_by_id(self, device_id: int) -> Optional[Dict[str, Any]]:
        """根据ID获取设备配置"""
        for device in self.devices_config:
            if device.get('device_info', {}).get('id') == device_id:
                return device
        return None
    
    def get_device_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """根据名称获取设备配置"""
        for device in self.devices_config:
            if device.get('name') == name:
                return device
        return None
    
    def get_device_names(self) -> List[str]:
        """获取所有设备名称列表"""
        return [device['name'] for device in self.devices_config]
    
    def get_device_mapping(self) -> Dict[int, str]:
        """获取设备ID到名称的映射"""
        mapping = {}
        for device in self.devices_config:
            device_info = device.get('device_info', {})
            mapping[device_info.get('id')] = device.get('name')
        return mapping

# 全局配置加载器实例
config_loader = ConfigLoader()

# 便捷函数
def get_device_config():
    """获取设备配置加载器"""
    return config_loader

def load_devices_from_config():
    """从配置文件加载设备列表"""
    loader = get_device_config()
    return loader.get_all_devices()

def get_device_name_by_id(device_id: int) -> str:
    """根据设备ID获取设备名称"""
    loader = get_device_config()
    device = loader.get_device_by_id(device_id)
    print( device)
    return device['name'] if device else f"未知设备_{device_id}"