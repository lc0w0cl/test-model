from flask.app import Flask


from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from services.model_service import ModelService
from services.inference_service import InferenceService
from services.performance_service import PerformanceService
from services.compression_service import CompressionService

from services.websocket_service import WebSocketService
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

# 停止压缩任务接口
@app.route('/api/compression/stop', methods=['POST'])
def stop_compression_task():
    """停止当前正在运行的压缩任务"""
    try:
        result = compression_service.stop_compression()
        return jsonify(result)
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'停止任务失败: {str(e)}'}), 500

if __name__ == '__main__':
    # 使用WebSocket服务运行应用，确保不影响主线程
    websocket_service.run(app, debug=True, host='0.0.0.0', port=5001, use_reloader=False)