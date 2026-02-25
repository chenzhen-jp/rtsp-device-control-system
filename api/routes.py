"""API路由聚合"""

from fastapi import APIRouter
from .device_routes import router as device_router, compatibility_router
from .control_routes import router as control_router

# 创建主API路由器
api_router = APIRouter()

# 包含子路由
api_router.include_router(device_router)
api_router.include_router(compatibility_router)  # 兼容性路由
api_router.include_router(control_router)