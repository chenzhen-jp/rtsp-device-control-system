"""WebSocket连接管理器 - 与remote_ctrl_api保持一致的实现"""

import json
import logging
from typing import Dict, List, Set
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """WebSocket连接管理器 - 与remote_ctrl_api一致的实现"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        # 为每个连接维护一个设备订阅列表
        self.connection_subscriptions: Dict[WebSocket, Set[str]] = {}

    async def connect(self, websocket: WebSocket):
        """接受WebSocket连接"""
        await websocket.accept()
        self.active_connections.append(websocket)
        # 初始化连接的设备订阅列表为空
        self.connection_subscriptions[websocket] = set()
        logger.info(f"WebSocket连接已建立，当前连接数: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """断开WebSocket连接"""
        # 从连接列表中移除
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        # 从订阅列表中移除连接
        if websocket in self.connection_subscriptions:
            del self.connection_subscriptions[websocket]
        logger.info(f"WebSocket连接已断开，剩余连接数: {len(self.active_connections)}")

    async def send_personal_message(self, message: str, websocket: WebSocket):
        """发送个人消息"""
        await websocket.send_text(message)

    def subscribe_to_device(self, websocket: WebSocket, device_name: str):
        """允许客户端订阅特定设备的更新"""
        if websocket in self.connection_subscriptions:
            self.connection_subscriptions[websocket].add(device_name)
        else:
            self.connection_subscriptions[websocket] = {device_name}
        logger.info(f"连接订阅设备 {device_name}，当前订阅数: {len(self.connection_subscriptions[websocket])}")

    def unsubscribe_from_device(self, websocket: WebSocket, device_name: str):
        """允许客户端取消订阅特定设备的更新"""
        if websocket in self.connection_subscriptions:
            self.connection_subscriptions[websocket].discard(device_name)
            # 如果订阅列表为空，删除连接的订阅记录
            if not self.connection_subscriptions[websocket]:
                del self.connection_subscriptions[websocket]
        logger.info(f"连接取消订阅设备 {device_name}")

    async def broadcast_to_device_subscribers(self, device_name: str, message: str):
        """只向订阅了特定设备的客户端广播消息"""
        disconnected_clients = []
        for websocket, subscriptions in self.connection_subscriptions.items():
            if device_name in subscriptions:
                try:
                    await websocket.send_text(message)
                except Exception as e:
                    logger.error(f"向设备 {device_name} 订阅者发送消息时出错: {e}")
                    disconnected_clients.append(websocket)

        # 清理所有断开的连接
        for websocket in disconnected_clients:
            self._cleanup_disconnected_client(websocket)

    def _cleanup_disconnected_client(self, websocket: WebSocket):
        """清理断开的客户端连接"""
        # 从连接列表中移除
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

        # 清理订阅记录
        if websocket in self.connection_subscriptions:
            subscribed_devices = list(self.connection_subscriptions[websocket])
            for device_name in subscribed_devices:
                self.unsubscribe_from_device(websocket, device_name)

    async def broadcast(self, message: str):
        """向所有连接的客户端广播消息"""
        disconnected_clients = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"广播消息时出错: {e}")
                disconnected_clients.append(connection)

        # 从连接列表中移除断开的连接
        for connection in disconnected_clients:
            self._cleanup_disconnected_client(connection)


# 全局连接管理器实例
state_manager = ConnectionManager()
image_manager = ConnectionManager()