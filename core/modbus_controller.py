"""Modbus通信模块 - 支持Modbus RTU/TCP协议控制"""

import asyncio
import logging
from typing import Dict, Any, Optional
from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException
from config import DeviceConfig

logger = logging.getLogger(__name__)

class ModbusController:
    """Modbus控制器"""
    
    def __init__(self):
        self.clients: Dict[str, Any] = {}  # device_name -> modbus_client
        self.connected_devices: set = set()
    
    async def connect_device(self, device: DeviceConfig) -> bool:
        """连接到设备的Modbus服务"""
        try:
            client = AsyncModbusTcpClient(
                host=device.ip,
                port=device.modbus_port,
                timeout=3
            )
            
            connection = await client.connect()
            if connection:
                self.clients[device.name] = client
                self.connected_devices.add(device.name)
                logger.info(f"Modbus连接已建立: {device.name}")
                return True
            else:
                logger.error(f"Modbus连接失败: {device.name}")
                return False
                
        except Exception as e:
            logger.error(f"Modbus连接异常 {device.name}: {e}")
            return False
    
    async def disconnect_device(self, device_name: str):
        """断开Modbus连接"""
        if device_name in self.clients:
            try:
                await self.clients[device_name].close()
            except Exception as e:
                logger.error(f"关闭Modbus连接失败 {device_name}: {e}")
            
            del self.clients[device_name]
            self.connected_devices.discard(device_name)
            logger.info(f"已断开Modbus连接: {device_name}")
    
    async def write_coil(self, device_name: str, address: int, value: bool) -> bool:
        """写入单个线圈"""
        try:
            if device_name not in self.clients:
                logger.error(f"设备未连接: {device_name}")
                return False
            
            client = self.clients[device_name]
            response = await client.write_coil(address, value)
            
            if not response.isError():
                logger.info(f"写入线圈成功: {device_name}, 地址:{address}, 值:{value}")
                return True
            else:
                logger.error(f"写入线圈失败: {response}")
                return False
                
        except ModbusException as e:
            logger.error(f"Modbus写入线圈异常 {device_name}: {e}")
            return False
    
    async def write_register(self, device_name: str, address: int, value: int) -> bool:
        """写入单个寄存器"""
        try:
            if device_name not in self.clients:
                logger.error(f"设备未连接: {device_name}")
                return False
            
            client = self.clients[device_name]
            response = await client.write_register(address, value)
            
            if not response.isError():
                logger.info(f"写入寄存器成功: {device_name}, 地址:{address}, 值:{value}")
                return True
            else:
                logger.error(f"写入寄存器失败: {response}")
                return False
                
        except ModbusException as e:
            logger.error(f"Modbus写入寄存器异常 {device_name}: {e}")
            return False
    
    async def write_registers(self, device_name: str, address: int, values: list) -> bool:
        """写入多个寄存器"""
        try:
            if device_name not in self.clients:
                logger.error(f"设备未连接: {device_name}")
                return False
            
            client = self.clients[device_name]
            response = await client.write_registers(address, values)
            
            if not response.isError():
                logger.info(f"写入多个寄存器成功: {device_name}, 地址:{address}")
                return True
            else:
                logger.error(f"写入多个寄存器失败: {response}")
                return False
                
        except ModbusException as e:
            logger.error(f"Modbus写入多个寄存器异常 {device_name}: {e}")
            return False
    
    def is_connected(self, device_name: str) -> bool:
        """检查设备是否已连接"""
        return device_name in self.connected_devices
    
    async def cleanup(self):
        """清理所有连接"""
        for device_name in list(self.clients.keys()):
            await self.disconnect_device(device_name)
        logger.info("Modbus控制器已清理")

# 全局实例
modbus_controller = ModbusController()