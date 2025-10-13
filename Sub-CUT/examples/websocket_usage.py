"""
WebSocket服务使用示例
展示如何在其他模块中使用WebSocket功能
"""

from services.websocket_service import WebSocketService

class ExampleService:
    def __init__(self, websocket_service: WebSocketService):
        self.websocket_service = websocket_service
    
    def notify_all_users(self, message):
        """通知所有用户"""
        self.websocket_service.broadcast_message(f"系统通知: {message}")
    
    def send_user_notification(self, user_id, title, message):
        """发送用户通知"""
        self.websocket_service.send_notification(title, message, user_id)
    
    def send_system_alert(self, message, level='warning'):
        """发送系统警告"""
        self.websocket_service.send_system_message(message, level)
    
    def welcome_new_user(self, username):
        """欢迎新用户"""
        welcome_msg = f"欢迎 {username} 加入聊天室！"
        self.websocket_service.broadcast_message(welcome_msg, include_sender=True)
    
    def send_private_message(self, from_user, to_user_id, message):
        """发送私人消息"""
        private_msg = f"来自 {from_user} 的私信: {message}"
        self.websocket_service.send_message_to_client(private_msg, to_user_id)
    
    def process_user_action(self, action_type, user_data):
        """处理用户操作并发送相应通知"""
        if action_type == 'login':
            self.welcome_new_user(user_data.get('username'))
        elif action_type == 'logout':
            logout_msg = f"{user_data.get('username')} 已离开聊天室"
            self.websocket_service.broadcast_message(logout_msg)
        elif action_type == 'error':
            error_msg = f"操作失败: {user_data.get('error')}"
            self.websocket_service.send_response(error_msg, user_data.get('user_id'))

# 使用示例
"""
# 在app.py或其他地方使用
from examples.websocket_usage import ExampleService

# 初始化服务
example_service = ExampleService(websocket_service)

# 在路由中使用
@app.route('/api/notify-all', methods=['POST'])
def notify_all():
    data = request.get_json()
    message = data.get('message')
    example_service.notify_all_users(message)
    return jsonify({'status': 'success'})

@app.route('/api/send-notification', methods=['POST'])
def send_notification():
    data = request.get_json()
    user_id = data.get('user_id')
    title = data.get('title')
    message = data.get('message')
    example_service.send_user_notification(user_id, title, message)
    return jsonify({'status': 'success'})
"""