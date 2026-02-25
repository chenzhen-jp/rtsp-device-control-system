# 设备控制系统

一个功能完整的工业设备控制系统，支持多设备管理、ZMQ通信、WebSocket实时推送和Modbus协议控制。

## 系统特性

- **多设备管理**: 支持多个设备的同时连接和管理
- **ZMQ通信**: 与设备端进行高效实时通信
- **WebSocket推送**: 状态和图像数据分离推送
- **控制权限管理**: 完整的控制权获取/释放机制
- **多种控制模式**: 支持移动、转向、急停等操作
- **Modbus协议**: 支持工业标准的Modbus TCP控制
- **RESTful API**: 提供完整的HTTP API接口

## 系统架构

```
device_control_system/
├── main.py                 # 主应用入口
├── config.py              # 系统配置
├── models/                # 数据模型
│   └── device_models.py   # 设备和控制模型
├── core/                  # 核心业务逻辑
│   ├── device_manager.py  # 设备管理器
│   ├── zmq_communicator.py # ZMQ通信模块
│   └── modbus_controller.py # Modbus控制模块
├── websocket/             # WebSocket服务
│   └── websocket_server.py # WebSocket服务器
├── api/                   # REST API
│   ├── device_routes.py   # 设备相关接口
│   ├── control_routes.py  # 控制相关接口
│   └── routes.py         # 路由聚合
└── test_system.py        # 系统测试脚本
```

## 安装部署

### 环境要求
- Python 3.8+
- pip包管理器

### 安装依赖
```bash
pip install -r requirements.txt
```

### 启动服务
```bash
python main.py
```

服务将在以下端口启动：
- HTTP API: http://localhost:8000
- 状态WebSocket: ws://localhost:8001  
- 图像WebSocket: ws://localhost:8002

## API接口说明

### 设备管理接口

#### 获取设备列表
```http
GET /api/devices/
```

#### 连接设备
```http
POST /api/devices/connect
Content-Type: application/json

{
    "deviceName": "truck1"
}
```

#### 断开设备连接
```http
POST /api/devices/disconnect
Content-Type: application/json

{
    "deviceName": "truck1"
}
```

#### 选择设备
```http
POST /api/devices/select
Content-Type: application/json

{
    "deviceName": "truck1"
}
```

#### 获取设备状态
```http
GET /api/devices/{device_name}/state
```

### 控制接口

#### 控制权限管理
```http
POST /api/control/permission
Content-Type: application/json

{
    "deviceName": "truck1",
    "action": "acquire"  // 或 "release"
}
```

#### 移动控制
```http
POST /api/control/move
Content-Type: application/json

{
    "deviceName": "truck1",
    "direction": "forward",  // forward, backward, left, right, forward_left, forward_right, backward_left, backward_right
    "speed": 200,
    "left_speed": 200,
    "right_speed": 200
}
```

#### 转向控制
```http
POST /api/control/turn
Content-Type: application/json

{
    "deviceName": "truck1",
    "direction": "left",  // left, right
    "angle": 30
}
```

#### 急停控制
```http
POST /api/control/emergency
Content-Type: application/json

{
    "deviceName": "truck1",
    "action": "stop"  // 或 "release"
}
```

#### Modbus写入
```http
POST /api/control/modbus/write
Content-Type: application/json

{
    "deviceName": "truck1",
    "register_type": "holding_register",  // coil, holding_register
    "address": 100,
    "value": 1,
    "count": 1
}
```

## WebSocket通信

### 状态WebSocket (端口 8001)
用于接收设备状态更新

**订阅消息格式:**
```json
{
    "type": "subscribe",
    "device": "truck1"
}
```

**取消订阅:**
```json
{
    "type": "unsubscribe", 
    "device": "truck1"
}
```

### 图像WebSocket (端口 8002)
用于接收设备图像数据

**消息格式与状态WebSocket相同**

## 系统配置

在 `config.py` 中可以配置：

- 设备信息（IP地址、端口号等）
- 通信超时设置
- 更新频率
- 服务器端口

## 测试验证

运行测试脚本验证系统功能：

```bash
python test_system.py
```

测试内容包括：
- API接口连通性测试
- 设备连接/断开测试
- 控制权限管理测试
- 各种控制指令测试
- WebSocket连接测试

## 使用示例

### 1. 连接并控制设备
```python
import requests

# 连接设备
requests.post('http://localhost:8000/api/devices/connect', 
              json={'deviceName': 'truck1'})

# 获取控制权
requests.post('http://localhost:8000/api/control/permission',
              json={'deviceName': 'truck1', 'action': 'acquire'})

# 发送移动指令
requests.post('http://localhost:8000/api/control/move',
              json={'deviceName': 'truck1', 'direction': 'forward', 'speed': 200})

# 释放控制权
requests.post('http://localhost:8000/api/control/permission',
              json={'deviceName': 'truck1', 'action': 'release'})
```

### 2. WebSocket客户端示例
```javascript
// 状态WebSocket连接
const stateWs = new WebSocket('ws://localhost:8001');
stateWs.onopen = function() {
    stateWs.send(JSON.stringify({
        type: 'subscribe',
        device: 'truck1'
    }));
};

stateWs.onmessage = function(event) {
    const data = JSON.parse(event.data);
    console.log('状态更新:', data);
};

// 图像WebSocket连接
const imageWs = new WebSocket('ws://localhost:8002');
imageWs.onopen = function() {
    imageWs.send(JSON.stringify({
        type: 'subscribe', 
        device: 'truck1'
    }));
};

imageWs.onmessage = function(event) {
    const data = JSON.parse(event.data);
    // 处理图像数据
    displayImage(data.data.image.data);
};
```

## 注意事项

1. **设备连接**: 必须先连接设备才能进行控制操作
2. **控制权限**: 大部分控制操作需要先获取控制权
3. **急停功能**: 急停操作无需控制权限，可随时执行
4. **资源清理**: 系统关闭时会自动清理所有连接
5. **错误处理**: 所有API都有完善的错误处理和返回信息

## 扩展开发

系统采用模块化设计，易于扩展：

- 添加新的控制指令：在 `zmq_communicator.py` 中添加命令映射
- 增加设备类型：在 `config.py` 中添加设备配置
- 扩展API功能：在 `api/` 目录下添加新的路由文件
- 增强通信协议：修改相应的通信模块

## 故障排除

常见问题及解决方案：

1. **连接失败**: 检查设备IP地址和端口配置
2. **权限拒绝**: 确认已获取控制权后再发送控制指令
3. **WebSocket连接失败**: 检查防火墙设置和端口占用情况
4. **Modbus通信异常**: 验证Modbus从站配置和网络连通性