"""设备数据模型定义"""

from typing import Optional
from pydantic import BaseModel
from dataclasses import dataclass

@dataclass
class DeviceState:
    """设备状态数据类"""
    # 基本信息
    devtype: Optional[str] = None
    device_id: Optional[int] = None
    device_name: Optional[str] = None
    
    # 运行状态
    vehicle_left_running: Optional[int] = None
    vehicle_right_running: Optional[int] = None
    vehicle_vel_left: Optional[int] = None
    vehicle_vel_right: Optional[int] = None
    lv_speed_left: Optional[int] = None
    lv_speed_right: Optional[int] = None
    
    # 报警信息
    alarm_info1: Optional[int] = None
    alarm_info2: Optional[int] = None
    plc_exception_status: Optional[int] = None
    strDanger: Optional[str] = None
    strLeftTurn: Optional[str] = None
    strRightTurn: Optional[str] = None
    
    # 控制权限
    ctrl_permission: Optional[str] = None  # RMT, PAD, PLC
    remote_ctrl_mode: Optional[str] = None
    
    # 自动运行状态
    AutoRunning: Optional[int] = None
    dispstatus: Optional[str] = None
    ctr_mod_remote: Optional[str] = None
    
    # GPS信息
    gps4326_lat: Optional[float] = None
    gps4326_lon: Optional[float] = None
    gps4326_alt: Optional[float] = None
    
    # 其他状态
    engineRpm: Optional[int] = None
    fuelLevel: Optional[int] = None
    hydraulicOilTemp: Optional[int] = None

class DeviceRequest(BaseModel):
    """设备请求模型"""
    deviceName: str

class DeviceSelectRequest(BaseModel):
    """设备选择请求模型"""
    deviceName: str

class ControlRequest(BaseModel):
    """控制请求基类"""
    deviceName: str

class MoveRequest(ControlRequest):
    """移动控制请求"""
    direction: str  # forward, backward, left, right, forward_left, forward_right, backward_left, backward_right
    speed: Optional[int] = None
    left_speed: Optional[int] = None
    right_speed: Optional[int] = None

class TurnRequest(ControlRequest):
    """转向控制请求"""
    direction: str  # left, right
    angle: Optional[int] = None

class EmergencyRequest(ControlRequest):
    """急停请求"""
    action: str  # stop, release

class ControlPermissionRequest(ControlRequest):
    """控制权限请求"""
    action: str  # acquire, release

class ModbusWriteRequest(ControlRequest):
    """Modbus写入请求"""
    register_type: str  # coil, holding_register
    address: int
    value: int
    count: Optional[int] = 1  # 用于多个寄存器写入