# WebSocket服务使用指南

## 概述

WebSocket服务已被提取到独立的模块中，提供了完整的实时通信功能。该服务支持消息回显、广播、私人消息等多种功能。

## 文件结构

```
services/
├── websocket_service.py    # WebSocket服务核心类
templates/
├── websocket_test.html     # WebSocket测试页面
examples/
├── websocket_usage.py      # 使用示例
docs/
├── websocket_service_guide.md  # 本文档
```

## 核心功能

### 1. 基础方法

- `init_socketio(app)` - 初始化SocketIO
- `run(app, **kwargs)` - 运行应用

### 2. 消息发送方法

- `send_response(message, to_client=None)` - 发送响应消息
- `broadcast_message(message, include_sender=False)` - 广播消息
- `send_message_to_client(message, client_id)` - 发送消息给指定客户端
- `send_welcome_message(message)` - 发送欢迎消息

### 3. 高级功能

- `send_notification(title, message, client_id=None)` - 发送通知
- `send_system_message(message, level='info')` - 发送系统消息
- `get_connected_clients()` - 获取连接客户端数量

## 使用示例

### 基本使用

```python
from services.websocket_service import WebSocketService

# 初始化WebSocket服务
websocket_service = WebSocketService()
socketio = websocket_service.init_socketio(app)

# 在其他地方调用
websocket_service.broadcast_message("系统通知：服务器维护完成")
websocket_service.send_notification("新消息", "您有一条新消息", user_id)
```

### 在路由中使用

```python
@app.route('/api/broadcast', methods=['POST'])
def broadcast_message():
    data = request.get_json()
    message = data.get('message')
    websocket_service.broadcast_message(f"管理员通知: {message}")
    return jsonify({'status': 'success'})

@app.route('/api/notify-user', methods=['POST'])
def notify_user():
    data = request.get_json()
    user_id = data.get('user_id')
    title = data.get('title')
    message = data.get('message')
    websocket_service.send_notification(title, message, user_id)
    return jsonify({'status': 'success'})
```

## 事件类型

### 客户端可监听的事件

- `connect` - 连接成功
- `disconnect` - 连接断开
- `message` - 普通消息
- `response` - 服务器响应
- `notification` - 通知消息
- `system_message` - 系统消息

### 客户端可发送的事件

- `message` - 发送普通消息
- `test_message` - 发送测试消息

## 前端JavaScript示例

```javascript
// 连接WebSocket
const socket = io();

// 监听各种事件
socket.on('connect', function() {
    console.log('WebSocket连接成功');
});

socket.on('message', function(data) {
    console.log('收到消息:', data.message);
});

socket.on('notification', function(data) {
    console.log('收到通知:', data.title, data.message);
});

socket.on('system_message', function(data) {
    console.log('系统消息:', data.message, '级别:', data.level);
});

// 发送消息
socket.emit('message', {message: '你好，服务器！'});
```

## 测试

访问 `http://localhost:5000/websocket-test` 可以测试WebSocket功能。

## 线程安全

WebSocket服务使用 `async_mode='threading'` 确保不会阻塞主线程，所有WebSocket操作都在独立线程中执行。

## 扩展功能

可以通过继承 `WebSocketService` 类来添加更多自定义功能：

```python
class CustomWebSocketService(WebSocketService):
    def send_chat_message(self, username, message, room=None):
        """发送聊天消息"""
        chat_data = {
            'username': username,
            'message': message,
            'timestamp': datetime.now().isoformat()
        }
        if room:
            emit('chat_message', chat_data, room=room)
        else:
            emit('chat_message', chat_data, broadcast=True)
```

## 注意事项

1. 确保安装了所需依赖：`pip install -r requirements.txt`
2. WebSocket服务需要在应用启动时初始化
3. 所有WebSocket操作都是异步的，不会阻塞HTTP请求
4. 客户端断开连接时会自动清理相关资源