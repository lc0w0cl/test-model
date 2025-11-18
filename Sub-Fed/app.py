
from flask import Flask, render_template, request,jsonify
from flask_socketio import SocketIO, emit
from flask_cors import CORS
import logging
from datetime import datetime

from services.federated_learning_service import FederatedLearningService
from services.model_compression_service import ModelCompressionService
from routes.inference_routes import create_inference_blueprint
from routes.model_routes import model_bp
from routes.compression_routes import create_compression_blueprint
from routes.federated_learning_routes import create_federated_learning_blueprint
from routes.performance_routes import create_performance_blueprint


from services.inference_service import InferenceService

federated_learning_service: FederatedLearningService = FederatedLearningService()
model_compression_service: ModelCompressionService # Declare only
inference_service: InferenceService = InferenceService()

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建Flask应用
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'

# 启用CORS
CORS(app, resources={r"/*": {"origins": "*"}})

# 初始化SocketIO
socketio = SocketIO(app, cors_allowed_origins="*")

# Initialize services that depend on socketio
model_compression_service = ModelCompressionService(socketio)

# 注册路由蓝图
app.register_blueprint(create_inference_blueprint(inference_service))
app.register_blueprint(model_bp)
app.register_blueprint(create_compression_blueprint(model_compression_service))
app.register_blueprint(create_federated_learning_blueprint(federated_learning_service))
app.register_blueprint(create_performance_blueprint(socketio))

# 存储连接的客户端
connected_clients = {}

# WebSocket回调函数，用于发送训练输出
async def websocket_callback(message):
    """发送消息到所有连接的客户端"""
    try:
        # 直接发送federation事件，消息已经是JSON字符串格式
        import json
        msg_data = json.loads(message)
        # 统一使用federation事件名
        socketio.emit('federation', msg_data)
    except Exception as e:
        logger.error(f"WebSocket发送失败: {str(e)}")

# 设置联邦学习服务的WebSocket回调
federated_learning_service.set_websocket_callback(websocket_callback)
inference_service.set_websocket_callback(websocket_callback)


@app.route('/')
def index():
    """主页面"""
    return render_template('index.html')

@app.route('/api/status')
def status():
    """API状态检查"""
    return {
        'status': 'running',
        'timestamp': datetime.now().isoformat(),
        'connected_clients': len(connected_clients)
    }

# WebSocket事件处理
@socketio.on('connect')
def handle_connect():
    """客户端连接事件"""
    client_id = request.sid
    connected_clients[client_id] = {
        'id': client_id,
        'connected_at': datetime.now().isoformat()
    }
    
    logger.info(f'客户端 {client_id} 已连接')
    
    # 向客户端发送连接确认
    emit('connected', {
        'client_id': client_id,
        'message': '连接成功'
    })

@socketio.on('disconnect')
def handle_disconnect():
    """客户端断开连接事件"""
    client_id = request.sid
    if client_id in connected_clients:
        del connected_clients[client_id]
    
    logger.info(f'客户端 {client_id} 已断开连接')

@socketio.on('message')
def handle_message(data):
    """处理客户端消息"""
    client_id = request.sid
    message = data.get('message', '')
    
    logger.info(f'收到消息: {message}')
    
    # 构造响应消息
    response = {
        'from': client_id,
        'message': message,
        'timestamp': datetime.now().isoformat()
    }
    
    # 广播消息给所有客户端
    emit('message', response, broadcast=True)





    

if __name__ == '__main__':
    print("启动WebSocket HTTP服务...")
    print("访问 http://localhost:5002 查看测试页面")
    socketio.run(app, host='0.0.0.0', port=5002, debug=True)