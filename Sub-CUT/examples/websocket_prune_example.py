"""
WebSocket剪枝示例
演示如何在剪枝过程中使用WebSocket实时发送进度信息
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask
from services.websocket_service import WebSocketService
from CUT.prune_utils import prune_net, SNIP_prune, set_websocket_service
import threading
import time

def create_app_with_websocket():
    """创建带有WebSocket的Flask应用"""
    app = Flask(__name__)
    
    # 初始化WebSocket服务
    websocket_service = WebSocketService()
    socketio = websocket_service.init_socketio(app)
    
    return app, websocket_service, socketio

def simulate_pruning_with_websocket(websocket_service):
    """模拟剪枝过程，发送WebSocket消息"""
    
    # 设置全局WebSocket服务（可选方式）
    set_websocket_service(websocket_service)
    
    # 模拟剪枝开始
    websocket_service.send_system_message("开始模型剪枝...", level='info')
    
    # 模拟批次处理
    num_batches = 10
    for i in range(num_batches):
        progress_msg = f'{i}/{num_batches} calculating gradient'
        print(progress_msg)
        
        # 发送进度更新
        websocket_service.send_system_message(
            f"剪枝进度: {progress_msg} ({(i/num_batches)*100:.1f}%)", 
            level='info'
        )
        
        # 模拟处理时间
        time.sleep(1)
    
    # 剪枝完成
    websocket_service.send_system_message("模型剪枝完成！", level='success')

def run_pruning_example():
    """运行剪枝示例"""
    app, websocket_service, socketio = create_app_with_websocket()
    
    @app.route('/')
    def home():
        return '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>WebSocket剪枝示例</title>
            <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.0.1/socket.io.js"></script>
        </head>
        <body>
            <h1>WebSocket剪枝进度监控</h1>
            <div id="messages"></div>
            <button onclick="startPruning()">开始剪枝</button>
            
            <script>
                const socket = io();
                const messagesDiv = document.getElementById('messages');
                
                socket.on('system_message', function(data) {
                    const messageElement = document.createElement('div');
                    messageElement.innerHTML = `[${data.level.toUpperCase()}] ${data.message} (${data.timestamp})`;
                    messageElement.style.color = data.level === 'success' ? 'green' : 
                                               data.level === 'error' ? 'red' : 'blue';
                    messagesDiv.appendChild(messageElement);
                    messagesDiv.scrollTop = messagesDiv.scrollHeight;
                });
                
                function startPruning() {
                    fetch('/start-pruning', {method: 'POST'});
                }
            </script>
        </body>
        </html>
        '''
    
    @app.route('/start-pruning', methods=['POST'])
    def start_pruning():
        # 在后台线程中运行剪枝
        threading.Thread(target=simulate_pruning_with_websocket, args=(websocket_service,)).start()
        return {'status': 'started'}
    
    print("启动WebSocket剪枝示例服务器...")
    print("访问 http://localhost:5000 查看示例")
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)

if __name__ == '__main__':
    run_pruning_example()