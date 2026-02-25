"""WebSocket推送问题诊断脚本"""

import asyncio
import websockets
import json
import aiohttp
import logging
import time

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class WebSocketDiagnostic:
    def __init__(self, base_url: str = "http://localhost:8001"):
        self.base_url = base_url
        self.ws_url = "ws://localhost:8001"
        
    async def check_http_endpoints(self):
        """检查HTTP端点状态"""
        logger.info("=== 检查HTTP端点 ===")
        async with aiohttp.ClientSession() as session:
            # 检查健康状态
            try:
                async with session.get(f"{self.base_url}/health") as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info(f"健康检查: {data}")
                    else:
                        logger.error(f"健康检查失败: {response.status}")
            except Exception as e:
                logger.error(f"健康检查异常: {e}")
            
            # 检查设备列表
            try:
                async with session.get(f"{self.base_url}/devices") as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info("设备列表:")
                        for device in data.get('devices', []):
                            status = "已连接" if device['connected'] else "未连接"
                            logger.info(f"  - {device['name']}: {status}")
                    else:
                        logger.error(f"设备列表获取失败: {response.status}")
            except Exception as e:
                logger.error(f"设备列表获取异常: {e}")
    
    async def connect_and_subscribe_device(self, device_name: str = "truck1"):
        """连接设备"""
        logger.info(f"=== 连接设备 {device_name} ===")
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(f"{self.base_url}/devices/{device_name}/connect") as response:
                    if response.status == 200:
                        data = await response.json()
                        logger.info(f"设备连接结果: {data}")
                        return data.get('status') == 'success'
                    else:
                        logger.error(f"设备连接失败: {response.status}")
                        return False
            except Exception as e:
                logger.error(f"设备连接异常: {e}")
                return False
    
    async def test_websocket_connection(self, device_name: str = "truck1"):
        """测试WebSocket连接和订阅"""
        logger.info("=== 测试WebSocket连接 ===")
        uri = f"{self.ws_url}/ws/device-state"
        
        try:
            async with websockets.connect(uri) as websocket:
                logger.info("WebSocket连接成功")
                
                # 发送订阅消息
                subscribe_msg = {
                    "type": "subscribe",
                    "device": device_name
                }
                await websocket.send(json.dumps(subscribe_msg, ensure_ascii=False))
                logger.info(f"已发送订阅消息: {subscribe_msg}")
                
                # 接收确认消息
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                    logger.info(f"收到确认消息: {response}")
                except asyncio.TimeoutError:
                    logger.error("订阅确认超时")
                    return False
                
                # 等待状态更新消息
                logger.info("开始监听状态更新消息...")
                message_count = 0
                start_time = time.time()
                
                try:
                    while message_count < 5 and (time.time() - start_time) < 30:
                        try:
                            message = await asyncio.wait_for(websocket.recv(), timeout=2.0)
                            message_count += 1
                            logger.info(f"收到第{message_count}条消息")
                            
                            try:
                                data = json.loads(message)
                                if data.get('type') == 'device_state_update':
                                    device = data.get('device_name')
                                    timestamp = data.get('timestamp')
                                    logger.info(f"设备 {device} 状态更新 - 时间戳: {timestamp}")
                                    # 显示部分状态数据
                                    content = data.get('data', {}).get('content', {})
                                    if content:
                                        logger.info(f"状态摘要: dispstatus={content.get('dispstatus')}, engineRpm={content.get('engineRpm')}")
                                else:
                                    logger.info(f"收到其他类型消息: {data.get('type')}")
                            except json.JSONDecodeError:
                                logger.warning("无法解析JSON消息")
                                
                        except asyncio.TimeoutError:
                            logger.info("等待消息超时...")
                            
                except Exception as e:
                    logger.error(f"接收消息时出错: {e}")
                
                logger.info(f"总共收到 {message_count} 条消息")
                return message_count > 0
                
        except Exception as e:
            logger.error(f"WebSocket连接失败: {e}")
            return False
    
    async def comprehensive_diagnosis(self):
        """综合诊断"""
        logger.info("=== 开始综合诊断 ===")
        
        # 1. 检查HTTP端点
        await self.check_http_endpoints()
        
        # 2. 连接设备
        device_connected = await self.connect_and_subscribe_device()
        if not device_connected:
            logger.error("设备连接失败，诊断终止")
            return
        
        # 等待连接稳定
        await asyncio.sleep(2)
        
        # 3. 再次检查设备状态
        await self.check_http_endpoints()
        
        # 4. 测试WebSocket
        websocket_works = await self.test_websocket_connection()
        
        # 5. 总结
        logger.info("=== 诊断总结 ===")
        logger.info(f"设备连接: {'成功' if device_connected else '失败'}")
        logger.info(f"WebSocket推送: {'正常' if websocket_works else '异常'}")
        
        if device_connected and websocket_works:
            logger.info("✅ 系统工作正常")
        else:
            logger.info("❌ 系统存在问题需要修复")

async def main():
    diagnostic = WebSocketDiagnostic()
    await diagnostic.comprehensive_diagnosis()

if __name__ == "__main__":
    asyncio.run(main())