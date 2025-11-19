"""
性能评估路由 - 处理模型性能评估相关的HTTP请求
"""

import logging
import os
import subprocess
import threading
import uuid
from flask import Blueprint, request, jsonify

# 配置日志
logger = logging.getLogger(__name__)

# 创建 Blueprint
performance_bp = Blueprint('performance_bp', __name__)

# 全局变量，用于存储SocketIO实例
socketio = None
# 全局字典，用于存储正在运行的评估任务 {task_id: process}
evaluation_tasks = {}

def create_performance_blueprint(sio):
    """
    创建并配置性能评估蓝图的工厂函数
    """
    global socketio
    socketio = sio
    return performance_bp

def run_evaluation_task(command, work_dir, task_id):
    """在后台线程中运行评估任务并流式传输日志"""
    process = None
    try:
        logger.info(f"Executing command: {' '.join(command)} in {work_dir} for task {task_id}")
        process = subprocess.Popen(
            command,
            cwd=work_dir,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            bufsize=1
        )
        evaluation_tasks[task_id] = process

        # 发送开始消息
        socketio.emit('evaluation', {'log': f'评估任务 {task_id} 已启动...'})
        socketio.emit('evaluation', {'log': f"工作目录: {work_dir}"})
        socketio.emit('evaluation', {'log': f"执行命令: {' '.join(command)}"})

        # 实时读取输出
        while True:
            line = process.stdout.readline()
            if not line:
                break
            log_line = line.strip()
            logger.info(f"Evaluation log: {log_line}")
            # 通过 WebSocket 发送日志
            socketio.emit('evaluation', {'log': log_line})

        process.wait()
        
        if process.returncode == 0:
            logger.info("评估任务成功完成。")
            socketio.emit('evaluation', {'log': '评估任务成功完成。'})
        else:
            error_msg = f"评估任务失败，退出代码: {process.returncode}"
            logger.error(error_msg)
            socketio.emit('evaluation', {'log': error_msg})

    except Exception as e:
        error_msg = f"执行评估任务 {task_id} 时发生异常: {str(e)}"
        logger.error(error_msg)
        socketio.emit('evaluation', {'log': error_msg})
    finally:
        # 任务结束或异常时，从字典中移除
        if task_id in evaluation_tasks:
            del evaluation_tasks[task_id]


@performance_bp.route('/api/performance/evaluate', methods=['POST'])
def evaluate_performance():
    """
    评估模型性能
    接收模型路径和数据集
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({'status': 'error', 'message': '请求体为空或非JSON格式'}), 400

        model_path = data.get('model_path')
        dataset = data.get('dataset') # dataset is not used for now
        task = data.get('task', 'semseg')  # 获取任务类型，默认为semseg

        if not model_path:
            return jsonify({'status': 'error', 'message': '缺少必需参数: model_path'}), 400

        logger.info(f"接收到性能评估请求: model_path={model_path}, task={task}")

        command = []
        work_dir = '/home/bd/data/LJK/Sub-Fed/FedHCA2'
        results_dir = '/home/bd/data/LJK/save_model'

        # Case 1: Federated Learning Model
        if model_path.endswith('checkpoints/checkpoint.pth'):
            try:
                # More robustly find the experiment name, which is the parent directory of 'checkpoints'
                exp_dir = os.path.dirname(os.path.dirname(model_path))
                exp_name = os.path.basename(exp_dir)
                
                if not exp_name:
                    raise ValueError("Experiment name is empty.")

                command = [
                    'python', 'test.py',
                    '--exp', exp_name,
                    '--results_dir', results_dir,
                    '--evaluate', '--save',
                    '--task', task
                ]
            except (IndexError, ValueError) as e:
                return jsonify({'status': 'error', 'message': f'无法从路径中提取有效的exp名称: {model_path}. Error: {e}'}), 400

        # Case 2: Compressed Model
        else:
            config_path = '/home/bd/data/LJK/save_model/config.yml'
            config_foundation = '/home/bd/data/LJK/save_model/config_foundation.yml'

            if model_path.endswith('foundation_model.pth'):
                # Assume compressed model
                config_path = config_foundation
            command = [
                'python', 'test.py',
                '--ckpt_path', model_path,
                '--results_dir', results_dir,
                '--config_path', config_path,
                '--evaluate', '--save',
                '--task', task
            ]

        if not command:
            return jsonify({'status': 'error', 'message': '无法根据模型路径确定评估命令'}), 400

        task_id = str(uuid.uuid4())
        # 在后台线程中运行命令
        thread = threading.Thread(target=run_evaluation_task, args=(command, work_dir, task_id))
        thread.daemon = True
        thread.start()

        return jsonify({
            'status': 'success',
            'message': '性能评估任务已启动，请通过WebSocket查看日志',
            'data': {
                'model_path': model_path,
                'command': ' '.join(command),
                'task_id': task_id
            }
        })

    except Exception as e:
        logger.error(f"性能评估接口异常: {str(e)}")
        return jsonify({'status': 'error', 'message': f'性能评估失败: {str(e)}'}), 500

@performance_bp.route('/api/performance/stop', methods=['POST'])
def stop_evaluation():
    """停止指定的评估任务"""
    data = request.get_json()
    task_id = data.get('task_id')
    if not task_id:
        return jsonify({'status': 'error', 'message': '缺少 task_id'}), 400

    process = evaluation_tasks.get(task_id)
    if not process:
        return jsonify({'status': 'error', 'message': '任务未找到或已结束'}), 404

    try:
        process.kill()  # 发送 SIGKILL 信号，等同于 kill -9
        logger.info(f"评估任务 {task_id} 已被强制停止。")
        # 在 run_evaluation_task 的 finally 块中会自动清理字典
        # 此处可以额外发送一个停止消息
        socketio.emit('evaluation', {'log': f'评估任务 {task_id} 已被用户手动停止。'})
        return jsonify({'status': 'success', 'message': f'任务 {task_id} 已成功停止。'})
    except Exception as e:
        logger.error(f"停止任务 {task_id} 时发生错误: {str(e)}")
        return jsonify({'status': 'error', 'message': f'停止任务失败: {str(e)}'}), 500