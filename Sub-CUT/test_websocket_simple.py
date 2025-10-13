#!/usr/bin/env python3
"""
简单的WebSocket服务测试
"""
from flask import Flask
from services.websocket_service import WebSocketService
import threading
import time

app = Flask(__name__) 

# 初始化WebSocket服务
websocket_service = WebSocketService()
socketio = websocket_service.init_socketio(app)

@app.route('/test')
def test_websocket():
    """测试WebSocket发送功能"""
    def send_test_messages():
        for i in range(3):
            try:
                websocket_service.send_system_message(
                    f"测试消息 {i+1}/3", 
                    level='info'
                )
                print(f"成功发送消息 {i+1}")
                time.sleep(1)
            except Exception as e:
                print(f"WebSocket发送失败: {e}")
    
    # 在后台线程中发送消息
    threading.Thread(target=send_test_messages, daemon=True).start()
    
    return {'status': 'success', 'message': '测试消息发送中...'}

if __name__ == '__main__':
    print("启动WebSocket测试服务器...")
    websocket_service.run(app, debug=True, host='0.0.0.0', port=5001, use_reloader=False)