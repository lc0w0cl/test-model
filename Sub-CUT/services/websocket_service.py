from flask_socketio import SocketIO, emit
from flask import request

class WebSocketService:
    def __init__(self):
        self.socketio = None
    
    def init_socketio(self, app):
        """初始化SocketIO"""
        self.socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')
        self._register_events()
        return self.socketio
    
    def send_response(self, message, to_client=None):
        """发送响应消息给指定客户端或当前客户端"""
        if self.socketio:
            response_data = {'message': message}
            if to_client:
                self.socketio.emit('response', response_data, room=to_client)
            else:
                self.socketio.emit('response', response_data)
    
    def broadcast_message(self, message, include_sender=False):
        """广播消息给所有连接的客户端"""
        if self.socketio:
            broadcast_data = {'message': message}
            self.socketio.emit('message', broadcast_data)
    
    def send_message_to_client(self, message, client_id):
        """发送消息给指定客户端"""
        if self.socketio:
            message_data = {'message': message}
            self.socketio.emit('message', message_data, room=client_id)
    
    def send_welcome_message(self, message="欢迎连接到WebSocket服务器！"):
        """发送欢迎消息"""
        if self.socketio:
            welcome_data = {'message': message}
            self.socketio.emit('message', welcome_data)
    
    def _register_events(self):
        """注册WebSocket事件处理器"""
        
        @self.socketio.on('connect')
        def handle_connect():
            print(f'客户端已连接: {request.sid}')
            self.send_welcome_message()

        @self.socketio.on('disconnect')
        def handle_disconnect():
            print(f'客户端已断开连接: {request.sid}')

        @self.socketio.on('message')
        def handle_message(data):
            message = data.get('message', '')
            print(f'收到消息: {message} 来自客户端: {request.sid}')
            
            # 回显消息给发送者
            self.send_response(f'服务器收到您的消息: {message}')
            
            # 广播消息给所有连接的客户端（除了发送者）
            self.broadcast_message(f'用户消息: {message}', include_sender=False)

        @self.socketio.on('test_message')
        def handle_test_message(data):
            message = data.get('message', '')
            print(f'收到测试消息: {message} 来自客户端: {request.sid}')
            
            # 发送确认响应
            self.send_response(f'测试消息已收到: {message}')
    
    def get_connected_clients(self):
        """获取当前连接的客户端数量"""
        if self.socketio:
            # 注意：这个方法在实际使用中可能需要根据具体需求调整
            return len(self.socketio.server.manager.rooms.get('/', {}))
        return 0
    
    def send_notification(self, title, message, client_id=None):
        """发送通知消息"""
        if self.socketio:
            notification_data = {
                'type': 'notification',
                'title': title,
                'message': message,
                'timestamp': __import__('datetime').datetime.now().isoformat()
            }
            
            if client_id:
                self.socketio.emit('notification', notification_data, room=client_id)
            else:
                self.socketio.emit('notification', notification_data)
    
    def send_system_message(self, message, level='info'):
        """发送系统消息"""
        if self.socketio:
            system_data = {
                'type': 'system',
                'level': level,  # info, warning, error, success
                'message': message,
                'timestamp': __import__('datetime').datetime.now().isoformat()
            }
            self.socketio.emit('system_message', system_data)
    
    def run(self, app, **kwargs):
        """运行SocketIO应用"""
        if self.socketio:
            return self.socketio.run(app, **kwargs)
        else:
            raise RuntimeError("SocketIO未初始化，请先调用init_socketio方法")