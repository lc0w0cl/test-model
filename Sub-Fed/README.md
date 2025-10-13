# 简单WebSocket HTTP服务

基于Flask和Flask-SocketIO构建的简单WebSocket消息服务。

## 功能特性

- ✅ WebSocket实时消息通信
- ✅ 客户端连接管理
- ✅ 简洁的Web测试界面
- ✅ 跨域支持(CORS)

## 安装依赖

```bash
pip install -r requirements.txt
```

## 启动服务

```bash
python app.py
```

或使用启动脚本:
```bash
./start.sh
```

服务将在 `http://localhost:5000` 启动

## API接口

### HTTP接口

- `GET /` - 主页面(测试界面)
- `GET /api/status` - 服务状态

### WebSocket事件

#### 客户端发送事件

- `connect` - 连接到服务器
- `disconnect` - 断开连接
- `message` - 发送消息

#### 服务器发送事件

- `connected` - 连接确认
- `message` - 接收消息

## 使用示例

### Python客户端示例

```python
import socketio

# 创建客户端
sio = socketio.Client()

@sio.event
def connect():
    print('连接成功')

@sio.event
def message(data):
    print(f'收到消息: {data["message"]}')

# 连接到服务器
sio.connect('http://localhost:5000')

# 发送消息
sio.emit('message', {'message': 'Hello World!'})

# 断开连接
sio.disconnect()
```

### JavaScript客户端示例

```javascript
// 连接到服务器
const socket = io('http://localhost:5000');

// 监听连接事件
socket.on('connect', function() {
    console.log('连接成功');
});

// 监听消息
socket.on('message', function(data) {
    console.log('收到消息:', data.message);
});

// 发送消息
socket.emit('message', {
    message: 'Hello World!'
});
```

## 测试

1. 启动服务: `python app.py`
2. 打开浏览器访问: `http://localhost:5000`
3. 使用Web界面测试消息收发
4. 或运行测试客户端: `python test_client.py`

## 配置

在 `app.py` 中可以修改:

- `SECRET_KEY`: Flask密钥
- `host`: 服务器地址 (默认: 0.0.0.0)
- `port`: 服务器端口 (默认: 5000)
- `debug`: 调试模式 (默认: True)