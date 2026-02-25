"""主应用文件"""

import uvicorn
import asyncio
import logging
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from config import APP_CONFIG
from api.routes import api_router
from core.device_manager_debug import device_manager
from core.zmq_communicator import zmq_communicator
from websocket.connection_manager import state_manager, image_manager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("启动设备控制系统...")
    
    # 启动后台任务
    try:
        # 启动状态更新任务
        state_update_task = asyncio.create_task(device_manager.periodic_state_update())
        logger.info("状态更新任务已启动")
        
        # 可以在这里添加其他后台任务
        # 例如图像更新任务、连接监控任务等
        
    except Exception as e:
        logger.error(f"后台任务启动失败: {e}")
    
    yield
    
    # 应用关闭时的清理工作
    logger.info("关闭设备控制系统...")
    
    # 清理ZMQ连接
    zmq_communicator.cleanup()
    
    # 注意：当前版本暂未启用Modbus控制器
    # await modbus_controller.cleanup()
    
    logger.info("系统关闭完成")

# 创建FastAPI应用
app = FastAPI(
    title="设备控制系统",
    description="支持多设备管理、ZMQ通信、WebSocket推送的工业设备控制系统",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 包含API路由
app.include_router(api_router)

@app.websocket("/ws/device-state")
async def websocket_device_state(websocket: WebSocket):
    """WebSocket端点用于实时设备状态更新"""
    try:
        logger.info("设备状态WebSocket连接已建立")
        
        # 添加到连接管理器
        await state_manager.connect(websocket)
        
        while True:
            # 检查是否有来自客户端的消息（如订阅/取消订阅请求）
            try:
                # 使用短超时检查是否有消息
                data = await asyncio.wait_for(websocket.receive_text(), timeout=0.1)
                message = json.loads(data)

                # 处理订阅/取消订阅消息
                if message.get('type') == 'subscribe':
                    device_name = message.get('device')
                    if device_name:
                        state_manager.subscribe_to_device(websocket, device_name)
                        logger.info(f"客户端订阅设备 {device_name} 状态更新")
                        # 发送确认消息
                        await websocket.send_text(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "subscribed"
                        }, ensure_ascii=False))
                elif message.get('type') == 'unsubscribe':
                    device_name = message.get('device')
                    if device_name:
                        state_manager.unsubscribe_from_device(websocket, device_name)
                        logger.info(f"客户端取消订阅设备 {device_name} 状态更新")
                        # 发送确认消息
                        await websocket.send_text(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "unsubscribed"
                        }, ensure_ascii=False))
            except asyncio.TimeoutError:
                # 没有收到消息，继续
                pass
            except WebSocketDisconnect:
                # 客户端断开连接，退出循环
                logger.info("客户端断开设备状态WebSocket连接")
                break
            except Exception as e:
                logger.error(f"处理WebSocket消息时出错: {e}")
                break

            # 等待一小段时间再检查下一次客户端消息
            await asyncio.sleep(0.05)

    except WebSocketDisconnect:
        logger.info("设备状态WebSocket连接断开")
    except Exception as e:
        logger.error(f"设备状态WebSocket处理过程中发生错误: {e}")
    finally:
        # 客户端断开连接时，取消对该设备的所有订阅
        try:
            if websocket in state_manager.connection_subscriptions:
                subscribed_devices = list(state_manager.connection_subscriptions[websocket])
                for device_name in subscribed_devices:
                    state_manager.unsubscribe_from_device(websocket, device_name)
        except Exception as e:
            logger.error(f"处理WebSocket断开连接时出错: {e}")
        finally:
            state_manager.disconnect(websocket)

@app.websocket("/ws/device-image")
async def websocket_device_image(websocket: WebSocket):
    """WebSocket端点用于实时设备图像更新"""
    try:
        logger.info("设备图像WebSocket连接已建立")
        
        # 添加到连接管理器
        await image_manager.connect(websocket)
        
        while True:
            # 检查是否有来自客户端的消息（如订阅/取消订阅请求）
            try:
                # 使用短超时检查是否有消息
                data = await asyncio.wait_for(websocket.receive_text(), timeout=0.1)
                message = json.loads(data)

                # 处理订阅/取消订阅消息
                if message.get('type') == 'subscribe':
                    device_name = message.get('device')
                    if device_name:
                        image_manager.subscribe_to_device(websocket, device_name)
                        logger.info(f"客户端订阅设备 {device_name} 图像更新")
                        # 发送确认消息
                        await websocket.send_text(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "subscribed"
                        }, ensure_ascii=False))
                elif message.get('type') == 'unsubscribe':
                    device_name = message.get('device')
                    if device_name:
                        image_manager.unsubscribe_from_device(websocket, device_name)
                        logger.info(f"客户端取消订阅设备 {device_name} 图像更新")
                        # 发送确认消息
                        await websocket.send_text(json.dumps({
                            "type": "subscription_confirmed",
                            "device": device_name,
                            "status": "unsubscribed"
                        }, ensure_ascii=False))
            except asyncio.TimeoutError:
                # 没有收到消息，继续
                pass
            except WebSocketDisconnect:
                # 客户端断开连接，退出循环
                logger.info("客户端断开设备图像WebSocket连接")
                break
            except Exception as e:
                logger.error(f"处理图像WebSocket消息时出错: {e}")
                break

            # 等待一小段时间再检查下一次客户端消息
            await asyncio.sleep(0.05)

    except WebSocketDisconnect:
        logger.info("设备图像WebSocket连接断开")
    except Exception as e:
        logger.error(f"设备图像WebSocket处理过程中发生错误: {e}")
    finally:
        # 客户端断开连接时，取消对该设备的所有订阅
        try:
            if websocket in image_manager.connection_subscriptions:
                subscribed_devices = list(image_manager.connection_subscriptions[websocket])
                for device_name in subscribed_devices:
                    image_manager.unsubscribe_from_device(websocket, device_name)
        except Exception as e:
            logger.error(f"处理图像WebSocket断开连接时出错: {e}")
        finally:
            image_manager.disconnect(websocket)

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "设备控制系统API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "connected_devices": len(device_manager.connected_devices),
        "selected_device": device_manager.selected_device
    }

@app.post("/devices/{device_name}/connect")
async def connect_device(device_name: str):
    """连接指定设备"""
    try:
        result = await device_manager.connect_device(device_name)
        return result
    except Exception as e:
        logger.error(f"连接设备失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/devices")
async def get_devices():
    """获取设备列表"""
    try:
        devices = device_manager.get_device_list()
        return {"devices": devices}
    except Exception as e:
        logger.error(f"获取设备列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=APP_CONFIG.host,
        port=APP_CONFIG.port,
        reload=True,
        log_level="info"
    )