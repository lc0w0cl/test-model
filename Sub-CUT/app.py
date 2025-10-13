from flask.app import Flask


from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from services.model_service import ModelService
from services.inference_service import InferenceService
from services.performance_service import PerformanceService
from services.compression_service import CompressionService

from services.websocket_service import WebSocketService
from CUT.prune_utils import prune_net, SNIP_prune, set_websocket_service
import threading

app: Flask = Flask(__name__)
# 启用跨域支持
CORS(app)

# 初始化服务
model_service = ModelService()
inference_service = InferenceService()
performance_service = PerformanceService()
compression_service = CompressionService()


# 初始化WebSocket服务
websocket_service = WebSocketService()
socketio = websocket_service.init_socketio(app)

# 设置全局WebSocket服务用于剪枝
set_websocket_service(websocket_service)

@app.route('/')
def home():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Flask服务器</title>
        <meta charset="utf-8">
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .container { max-width: 600px; margin: 0 auto; }
            .link-box { 
                display: block; 
                padding: 15px; 
                margin: 10px 0; 
                background-color: #f8f9fa; 
                border: 1px solid #dee2e6; 
                border-radius: 5px; 
                text-decoration: none; 
                color: #495057;
                transition: background-color 0.3s;
            }
            .link-box:hover { background-color: #e9ecef; }
            .link-title { font-weight: bold; color: #007bff; }
            .link-desc { font-size: 0.9em; color: #6c757d; margin-top: 5px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>欢迎使用Flask服务器</h1>
            <p>服务器运行正常！选择下面的功能进行测试：</p>
            
            <a href="/api/status" class="link-box">
                <div class="link-title">API状态检查</div>
                <div class="link-desc">查看服务器API运行状态</div>
            </a>
            
            <a href="/websocket-test" class="link-box">
                <div class="link-title">WebSocket测试</div>
                <div class="link-desc">测试WebSocket实时通信功能</div>
            </a>
            
            <a href="/compression-status" class="link-box">
                <div class="link-title">压缩状态管理</div>
                <div class="link-desc">实时监控模型压缩状态，支持状态查询和任务控制</div>
            </a>
            
            <a href="/api/pruning/demo" class="link-box">
                <div class="link-title">模型剪枝演示</div>
                <div class="link-desc">实时监控模型剪枝进度，支持WebSocket推送</div>
            </a>
            
            <a href="/api/compression/status" class="link-box">
                <div class="link-title">压缩服务状态</div>
                <div class="link-desc">查看当前模型压缩任务状态，判断是否可以开启新的压缩任务</div>
            </a>
            
            <a href="/api/compression/compress" class="link-box">
                <div class="link-title">开始模型压缩</div>
                <div class="link-desc">启动模型压缩任务，支持WebSocket实时进度监控</div>
            </a>
            
            <a href="/federated-test" class="link-box">
                <div class="link-title">联邦学习参与者管理</div>
                <div class="link-desc">添加和管理联邦学习参与者，启动联邦学习训练</div>
            </a>
            
            <a href="/api/federated-learning/quick-start" class="link-box">
                <div class="link-title">快速启动联邦学习</div>
                <div class="link-desc">使用默认配置快速启动联邦学习训练</div>
            </a>
        </div>
    </body>
    </html>
    '''

@app.route('/websocket-test')
def websocket_test():
    return render_template('websocket_test.html')

@app.route('/compression-status')
def compression_status_page():
    """压缩状态管理页面"""
    return render_template('compression_status.html')

@app.route('/api/status')
def api_status():
    return jsonify({
        'status': 'success',
        'message': 'Flask服务器运行正常',
        'version': '1.0.0'
    })



# 获取模型列表接口
@app.route('/api/models', methods=['GET'])
def get_models():
    try:
        models = model_service.get_model_list()
        return jsonify({
            'status': 'success',
            'data': models,
            'message': '模型列表获取成功'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'获取模型列表失败: {str(e)}'
        }), 500


# 性能评估接口
@app.route('/api/performance/evaluate', methods=['POST'])
def evaluate_performance():
    try:
        data = request.get_json()
        model_id = data.get('model_id')
        test_data = data.get('test_data')
        metrics = data.get('metrics', ['accuracy', 'precision', 'recall'])
        
        result = performance_service.evaluate_model(model_id, test_data, metrics)
        return jsonify({
            'status': 'success',
            'data': result,
            'message': '性能评估完成'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'性能评估失败: {str(e)}'
        }), 500

# 查询压缩服务状态接口
@app.route('/api/compression/status', methods=['GET'])
def get_compression_status():
    """查询当前压缩服务状态"""
    try:
        status_info = compression_service.get_status()
        return jsonify({
            'status': 'success',
            'data': status_info,
            'message': '状态查询成功'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'状态查询失败: {str(e)}'
        }), 500

# 模型压缩接口
@app.route('/api/compression/compress', methods=['POST'])
def compress_model():
    try:
        data = request.get_json()
        model_id = data.get('model_name')
        compression_type = data.get('algorithm', 'quantization')
        compression_rate = data.get('compression_rate', 90)
        
        #result = compression_service.compress_model(model_id, compression_type, compression_params)
        result = compression_service.compress_model(model_id,compression_rate, compression_type, websocket_service)
        return jsonify({
            'status': 'success',
            'data': result,
            'message': '模型压缩完成'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'模型压缩失败: {str(e)}'
        }), 500

# 模型剪枝接口
@app.route('/api/pruning/start', methods=['POST'])
def start_pruning():
    """启动模型剪枝，支持WebSocket实时进度推送"""
    try:
        data = request.get_json()
        pruning_type = data.get('pruning_type', 'standard')  # 'standard' 或 'snip'
        num_batches = data.get('num_batches', 10)
        keep_ratio = data.get('keep_ratio', 0.5)
        
        # 发送开始消息
        websocket_service.send_system_message(
            f"开始{pruning_type}剪枝 - 批次数: {num_batches}, 保留比例: {keep_ratio}", 
            level='info'
        )
        
        def run_pruning():
            try:
                # 这里应该是实际的模型、损失函数、数据加载器等
                # 由于这是示例，我们模拟剪枝过程
                import time
                
                for i in range(num_batches):
                    progress_msg = f'{i+1}/{num_batches} calculating gradient'
                    print(progress_msg)
                    
                    websocket_service.send_system_message(
                        f"剪枝进度: {progress_msg} ({((i+1)/num_batches)*100:.1f}%)", 
                        level='info'
                    )
                    
                    # 模拟处理时间
                    time.sleep(0.5)
                
                # 完成消息
                websocket_service.send_system_message(
                    f"{pruning_type}剪枝完成！", 
                    level='success'
                )
                
            except Exception as e:
                websocket_service.send_system_message(
                    f"剪枝过程出错: {str(e)}", 
                    level='error'
                )
        
        # 在后台线程中运行剪枝
        threading.Thread(target=run_pruning, daemon=True).start()
        
        return jsonify({
            'status': 'success',
            'message': '剪枝任务已启动，请通过WebSocket监控进度'
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'启动剪枝失败: {str(e)}'
        }), 500

@app.route('/api/pruning/demo')
def pruning_demo():
    """剪枝演示页面"""
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>模型剪枝演示</title>
        <meta charset="utf-8">
        <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.0.1/socket.io.js"></script>
        <style>
            body { font-family: Arial, sans-serif; margin: 20px; }
            .container { max-width: 800px; margin: 0 auto; }
            .messages { 
                border: 1px solid #ccc; 
                height: 300px; 
                overflow-y: auto; 
                padding: 10px; 
                margin: 20px 0;
                background-color: #f9f9f9;
            }
            .message { 
                margin: 5px 0; 
                padding: 5px;
                border-radius: 3px;
            }
            .info { background-color: #d1ecf1; color: #0c5460; }
            .success { background-color: #d4edda; color: #155724; }
            .error { background-color: #f8d7da; color: #721c24; }
            .warning { background-color: #fff3cd; color: #856404; }
            button { 
                padding: 10px 20px; 
                margin: 5px; 
                border: none; 
                border-radius: 5px; 
                cursor: pointer;
                background-color: #007bff;
                color: white;
            }
            button:hover { background-color: #0056b3; }
            .form-group { margin: 10px 0; }
            label { display: inline-block; width: 120px; }
            input, select { padding: 5px; margin-left: 10px; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>模型剪枝实时监控</h1>
            
            <div class="form-group">
                <label>剪枝类型:</label>
                <select id="pruningType">
                    <option value="standard">标准剪枝</option>
                    <option value="snip">SNIP剪枝</option>
                </select>
            </div>
            
            <div class="form-group">
                <label>批次数量:</label>
                <input type="number" id="numBatches" value="10" min="1" max="100">
            </div>
            
            <div class="form-group">
                <label>保留比例:</label>
                <input type="number" id="keepRatio" value="0.5" min="0.1" max="1.0" step="0.1">
            </div>
            
            <button onclick="startPruning()">开始剪枝</button>
            <button onclick="clearMessages()">清空消息</button>
            
            <div class="messages" id="messages"></div>
            
            <div id="status">状态: 等待开始</div>
        </div>
        
        <script>
            const socket = io();
            const messagesDiv = document.getElementById('messages');
            const statusDiv = document.getElementById('status');
            
            socket.on('connect', function() {
                addMessage('WebSocket连接成功', 'success');
                statusDiv.textContent = '状态: 已连接';
            });
            
            socket.on('disconnect', function() {
                addMessage('WebSocket连接断开', 'error');
                statusDiv.textContent = '状态: 连接断开';
            });
            
            socket.on('system_message', function(data) {
                addMessage(`[${data.level.toUpperCase()}] ${data.message}`, data.level);
            });
            
            function addMessage(message, level = 'info') {
                const messageElement = document.createElement('div');
                messageElement.className = `message ${level}`;
                messageElement.innerHTML = `${new Date().toLocaleTimeString()} - ${message}`;
                messagesDiv.appendChild(messageElement);
                messagesDiv.scrollTop = messagesDiv.scrollHeight;
            }
            
            function startPruning() {
                const pruningType = document.getElementById('pruningType').value;
                const numBatches = parseInt(document.getElementById('numBatches').value);
                const keepRatio = parseFloat(document.getElementById('keepRatio').value);
                
                fetch('/api/pruning/start', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        pruning_type: pruningType,
                        num_batches: numBatches,
                        keep_ratio: keepRatio
                    })
                })
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'success') {
                        addMessage('剪枝任务已提交', 'success');
                        statusDiv.textContent = '状态: 剪枝进行中...';
                    } else {
                        addMessage(`错误: ${data.message}`, 'error');
                    }
                })
                .catch(error => {
                    addMessage(`请求失败: ${error}`, 'error');
                });
            }
            
            function clearMessages() {
                messagesDiv.innerHTML = '';
            }
        </script>
    </body>
    </html>
    '''

if __name__ == '__main__':
    # 使用WebSocket服务运行应用，确保不影响主线程
    websocket_service.run(app, debug=True, host='0.0.0.0', port=5001, use_reloader=False)