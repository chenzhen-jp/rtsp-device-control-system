# WebSocket架构统一说明

## 概述
本次修改将device_control_system的WebSocket架构从"多端口单端点"改为"单端口多端点"，与前端架构保持一致。

## 修改内容

### 1. 新增统一WebSocket服务器
- **文件**: `websocket/unified_websocket_server.py`
- **功能**: 实现单端口（8000）上的多端点架构
- **端点**:
  - `/ws/device-state`: 设备状态更新
  - `/ws/device-image`: 设备图像更新

### 2. 主程序修改
- **文件**: `main.py`
- **改动**: 
  - 导入统一WebSocket服务器
  - 启动单一WebSocket服务器实例
  - 使用端口8000替代原来的8001和8002

### 3. 配置更新
- **文件**: `config.py`
- **新增**: `websocket_port` 配置项，默认值8000

## 架构对比

### 修改前（多端口单端点）
```
端口8001: /ws/device-state
端口8002: /ws/device-image
```

### 修改后（单端口多端点）
```
端口8000:
  ├── /ws/device-state
  └── /ws/device-image
```

## 前端兼容性

前端WebSocket连接URL保持不变：
- 状态更新: `ws://host:8000/ws/device-state`
- 图像更新: `ws://host:8000/ws/device-image`

## 测试

提供了测试脚本 `test_unified_websocket.py` 来验证WebSocket功能：
```bash
python test_unified_websocket.py
```

## 启动服务

```bash
python main.py
```

服务将在端口8000上启动统一WebSocket服务器。

## 注意事项

1. **向前兼容**: 此修改不影响现有API接口
2. **配置灵活**: 可通过修改 `config.py` 中的 `websocket_port` 来调整端口
3. **日志完善**: 提供详细的连接和消息处理日志
4. **错误处理**: 包含完善的异常处理和连接清理机制