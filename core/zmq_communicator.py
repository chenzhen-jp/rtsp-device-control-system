"""ZMQ通信模块 - 处理与设备的实时通信"""

import zmq
import json
import logging
import time
from typing import Dict, Any, Optional
from config import DeviceConfig

logger = logging.getLogger(__name__)

class ZMQCommunicator:
    """ZMQ通信器 - 管理与多个设备的连接"""
    
    def __init__(self):
        self.context = zmq.Context()
        self.sockets: Dict[str, Dict[str, zmq.Socket]] = {}  # device_name -> {type: socket}
        self.running = False
        
    def connect_device(self, device: DeviceConfig) -> bool:
        """连接到指定设备"""
        device_name = device.name
        logger.info(f"ZMQ开始连接设备: {device_name} ({device.ip}:{device.req_port})")
        
        try:
            # 创建REQ socket用于发送指令
            logger.info(f"创建REQ socket: tcp://{device.ip}:{device.req_port}")
            req_socket = self.context.socket(zmq.REQ)
            req_socket.connect(f"tcp://{device.ip}:{device.req_port}")
            req_socket.setsockopt(zmq.RCVTIMEO, 3000)
            req_socket.setsockopt(zmq.SNDTIMEO, 3000)
            logger.info(f"REQ socket创建成功")
            
            # 创建SUB socket用于接收状态更新
            logger.info(f"创建STATE socket: tcp://{device.ip}:{device.state_port}")
            state_socket = self.context.socket(zmq.SUB)
            state_socket.connect(f"tcp://{device.ip}:{device.state_port}")
            state_socket.setsockopt_string(zmq.SUBSCRIBE, "")
            state_socket.setsockopt(zmq.RCVTIMEO, 1000)
            logger.info(f"STATE socket创建成功")
            
            # 创建SUB socket用于接收图像数据
            logger.info(f"创建IMAGE socket: tcp://{device.ip}:{device.image_port}")
            image_socket = self.context.socket(zmq.SUB)
            image_socket.connect(f"tcp://{device.ip}:{device.image_port}")
            image_socket.setsockopt_string(zmq.SUBSCRIBE, "")
            image_socket.setsockopt(zmq.RCVTIMEO, 1000)
            logger.info(f"IMAGE socket创建成功")
            
            # 存储sockets
            self.sockets[device_name] = {
                'req': req_socket,
                'state': state_socket,
                'image': image_socket
            }
            
            logger.info(f"ZMQ连接已建立: {device_name} ({device.ip}), sockets数量: {len(self.sockets)}")
            return True
            
        except Exception as e:
            logger.error(f"ZMQ连接失败 {device_name}: {e}")
            logger.exception("详细错误信息:")
            return False
    
    def disconnect_device(self, device_name: str):
        """断开指定设备的连接"""
        if device_name in self.sockets:
            for socket_type, socket in self.sockets[device_name].items():
                try:
                    socket.close()
                except Exception as e:
                    logger.error(f"关闭socket失败 {device_name}-{socket_type}: {e}")
            
            del self.sockets[device_name]
            logger.info(f"已断开设备连接: {device_name}")
    
    def send_command(self, device_name: str, command: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """发送指令到设备"""
        try:
            if device_name not in self.sockets:
                return {"status": "error", "message": "设备未连接"}
            
            req_socket = self.sockets[device_name]['req']
            
            # 准备PDS协议消息
            message = self._prepare_pds_message(command, params or {})
            
            # 发送消息
            req_socket.send_json(message)
            
            # 接收响应
            try:
                response = req_socket.recv_json()
                return {"status": "success", "response": response}
            except zmq.Again:
                return {"status": "success", "message": "指令已发送"}
                
        except Exception as e:
            logger.error(f"发送指令失败 {device_name}: {e}")
            return {"status": "error", "message": str(e)}
    
    def receive_state_updates(self, device_name: str) -> Optional[Dict[str, Any]]:
        """接收设备状态更新"""
        logger.debug(f"尝试接收 {device_name} 的状态更新")
        try:
            if device_name not in self.sockets:
                logger.debug(f"设备 {device_name} 未连接")
                return None
            
            state_socket = self.sockets[device_name]['state']
            try:
                message = state_socket.recv_json(flags=zmq.NOBLOCK)
                logger.info(f"收到 {device_name} 的状态更新: {message}")
                return message
            except zmq.Again:
                logger.debug(f"设备 {device_name} 暂无状态更新")
                return None
        except Exception as e:
            logger.error(f"接收状态更新失败 {device_name}: {e}")
            return None
    
    def receive_image_updates(self, device_name: str) -> Optional[bytes]:
        """接收设备图像更新"""
        try:
            if device_name not in self.sockets:
                return None
            
            image_socket = self.sockets[device_name]['image']
            try:
                message = image_socket.recv(flags=zmq.NOBLOCK)
                return message
            except zmq.Again:
                return None
        except Exception as e:
            logger.error(f"接收图像更新失败 {device_name}: {e}")
            return None
    
    def _prepare_pds_message(self, command: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """准备PDS协议格式的消息"""
        command_mapping = {
            # 控制权管理
            "ACQUIRE_CONTROL": "RmtCtrlModeEnable",
            "RELEASE_CONTROL": "RmtCtrlModeDisable",
            
            # 移动控制
            "MOVE_FORWARD": "LV_SetSpeed_Chk",
            "MOVE_BACKWARD": "LV_SetSpeed_Chk",
            "MOVE_LEFT": "LV_SetSpeed_Chk",
            "MOVE_RIGHT": "LV_SetSpeed_Chk",
            "MOVE_FORWARD_LEFT": "LV_SetSpeed_Chk",
            "MOVE_FORWARD_RIGHT": "LV_SetSpeed_Chk",
            "MOVE_BACKWARD_LEFT": "LV_SetSpeed_Chk",
            "MOVE_BACKWARD_RIGHT": "LV_SetSpeed_Chk",
            
            # 旋转控制
            "TURN_LEFT": "LV_SetTurn",
            "TURN_RIGHT": "LV_SetTurn",
            
            # 急停控制
            "EMERGENCY_STOP": "EMGStop",
            "EMERGENCY_RELEASE": "EMGRelease",
            
            # LED控制
            "CONTROL_LED": "GS_Led"
        }
        
        msg_id = command_mapping.get(command, command)
        
        return {
            "head_id": "Device",
            "msg_id": msg_id,
            "result": 0,
            "serial": str(int(time.time() * 1000) % 100000),
            "src": "control_center",
            "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "token": "control_token",
            "version": "V1.0",
            "content": params
        }
    
    def cleanup(self):
        """清理所有连接"""
        for device_name in list(self.sockets.keys()):
            self.disconnect_device(device_name)
        self.context.term()
        logger.info("ZMQ通信器已清理")

# 全局实例
zmq_communicator = ZMQCommunicator()