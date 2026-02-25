"""控制相关API路由"""

from fastapi import APIRouter
import logging
from core.device_manager import device_manager
from core.zmq_communicator import zmq_communicator
from core.modbus_controller import modbus_controller
from config import DEVICE_ID_MAPPING
from models.device_models import (
    ControlPermissionRequest, 
    MoveRequest, 
    TurnRequest, 
    EmergencyRequest,
    ModbusWriteRequest
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/control", tags=["设备控制"])

@router.post("/permission")
async def control_permission(request: ControlPermissionRequest):
    """控制权限管理"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    if request.action == "acquire":
        result = await device_manager.acquire_control(device_name)
    elif request.action == "release":
        result = await device_manager.release_control(device_name)
    else:
        return {"status": "error", "message": f"无效的操作: {request.action}"}
    
    return result

@router.post("/move")
async def move_control(request: MoveRequest):
    """移动控制"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # 检查控制权限
    if not device_manager.is_control_acquired(device_name):
        return {"status": "error", "message": f"未获取控制权: {device_name}"}
    
    # 准备移动参数
    params = {}
    if request.speed is not None:
        params["speed"] = request.speed
    if request.left_speed is not None:
        params["left_speed"] = request.left_speed
    if request.right_speed is not None:
        params["right_speed"] = request.right_speed
    
    # 映射方向到具体命令
    direction_mapping = {
        "forward": "MOVE_FORWARD",
        "backward": "MOVE_BACKWARD", 
        "left": "MOVE_LEFT",
        "right": "MOVE_RIGHT",
        "forward_left": "MOVE_FORWARD_LEFT",
        "forward_right": "MOVE_FORWARD_RIGHT",
        "backward_left": "MOVE_BACKWARD_LEFT",
        "backward_right": "MOVE_BACKWARD_RIGHT"
    }
    
    command = direction_mapping.get(request.direction)
    if not command:
        return {"status": "error", "message": f"无效的方向: {request.direction}"}
    
    result = zmq_communicator.send_command(device_name, command, params)
    return result

@router.post("/turn")
async def turn_control(request: TurnRequest):
    """转向控制"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # 检查控制权限
    if not device_manager.is_control_acquired(device_name):
        return {"status": "error", "message": f"未获取控制权: {device_name}"}
    
    # 准备转向参数
    params = {}
    if request.angle is not None:
        params["angle"] = request.angle
    
    # 映射方向到具体命令
    direction_mapping = {
        "left": "TURN_LEFT",
        "right": "TURN_RIGHT"
    }
    
    command = direction_mapping.get(request.direction)
    if not command:
        return {"status": "error", "message": f"无效的方向: {request.direction}"}
    
    result = zmq_communicator.send_command(device_name, command, params)
    return result

@router.post("/emergency")
async def emergency_control(request: EmergencyRequest):
    """急停控制"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # 急停操作不需要控制权限检查
    
    if request.action == "stop":
        command = "EMERGENCY_STOP"
    elif request.action == "release":
        command = "EMERGENCY_RELEASE"
    else:
        return {"status": "error", "message": f"无效的操作: {request.action}"}
    
    result = zmq_communicator.send_command(device_name, command)
    return result

@router.post("/modbus/write")
async def modbus_write(request: ModbusWriteRequest):
    """Modbus写入操作"""
    device_name = request.deviceName
    if request.deviceName.isdigit():
        device_id = int(request.deviceName)
        device_name = DEVICE_ID_MAPPING.get(device_id, request.deviceName)
    
    # 检查Modbus连接
    if not modbus_controller.is_connected(device_name):
        return {"status": "error", "message": f"Modbus未连接: {device_name}"}
    
    try:
        if request.register_type == "coil":
            success = await modbus_controller.write_coil(device_name, request.address, bool(request.value))
        elif request.register_type == "holding_register":
            if request.count > 1:
                # 写入多个寄存器
                values = [request.value] * request.count
                success = await modbus_controller.write_registers(device_name, request.address, values)
            else:
                # 写入单个寄存器
                success = await modbus_controller.write_register(device_name, request.address, request.value)
        else:
            return {"status": "error", "message": f"无效的寄存器类型: {request.register_type}"}
        
        if success:
            return {"status": "success", "message": f"Modbus写入成功: {device_name}"}
        else:
            return {"status": "error", "message": f"Modbus写入失败: {device_name}"}
            
    except Exception as e:
        logger.error(f"Modbus写入异常 {device_name}: {e}")
        return {"status": "error", "message": f"Modbus写入异常: {str(e)}"}

@router.get("/status")
async def get_control_status():
    """获取控制状态"""
    control_status = {
        "selected_device": device_manager.selected_device,
        "control_permissions": device_manager.control_acquired,
        "connected_devices": list(device_manager.connected_devices)
    }
    
    return {"status": "success", "data": control_status}