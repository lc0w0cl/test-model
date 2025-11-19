"""
模型压缩路由 - 处理模型压缩相关的HTTP请求
"""

from flask import Blueprint, request, jsonify
import logging
from services.model_compression_service import ModelCompressionService
from config import MODEL_SAVE_PATH, DEFAULT_GPU_ID

# 配置日志
logger = logging.getLogger(__name__)

# 创建 Blueprint
compression_bp = Blueprint('compression_bp', __name__)

# 全局变量，用于存储服务实例
compression_service = None

def create_compression_blueprint(service_instance: ModelCompressionService):
    """
    创建并配置模型压缩蓝图的工厂函数
    """
    global compression_service
    compression_service = service_instance
    return compression_bp

@compression_bp.route('/api/workflow/compression/start', methods=['POST'])
def start_compression():
    """
    启动模型压缩任务
    简化接口: 只需要提供 prune_method(压缩算法)、prune_ratio(压缩率)、dataset(数据集)
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'status': 'error',
                'message': '请求体为空或非JSON格式'
            }), 400
        
        # 获取必需参数
        prune_method = data.get('prune_method', 'l1')  # 压缩算法: l1, l2, random
        prune_ratio = data.get('compression_rate', 0.5)     # 压缩率: 0-1之间
        dataset = data.get('dataset', 'nyud')          # 数据集: nyud, pascal等
        gpu_id = data.get('gpu_id', DEFAULT_GPU_ID)    # GPU ID
        

        prune_ratio = prune_ratio/100
        print(prune_ratio)
        # 验证压缩率
        if not isinstance(prune_ratio, (int, float)) or prune_ratio <= 0 or prune_ratio >= 1:
            return jsonify({
                'status': 'error',
                'message': 'prune_ratio 必须是 0 到 1 之间的数值'
            }), 400
        
        # 验证压缩算法
        if prune_method not in ['l1', 'l2', 'random']:
            return jsonify({
                'status': 'error',
                'message': 'prune_method 必须是 l1, l2 或 random'
            }), 400
        
        # 使用默认配置文件
        config_path = 'configs/nyud_mt.yml'
        
        # 生成实验名称
        exp_name = f"{dataset}_mt_prune{int(prune_ratio*100)}"
        
        # 其他参数使用默认值,从配置文件获取模型保存路径
        results_dir = MODEL_SAVE_PATH
        prune_scope = 'all'
        remove_prune = True
        nproc_per_node = 1
        
        logger.info(f"启动压缩任务: dataset={dataset}, method={prune_method}, ratio={prune_ratio}")
        
        # 启动压缩任务
        result = compression_service.start_compression(
            config_path=config_path,
            exp=exp_name,
            results_dir=results_dir,
            prune_ratio=prune_ratio,
            prune_scope=prune_scope,
            prune_method=prune_method,
            remove_prune=remove_prune,
            nproc_per_node=nproc_per_node,
            dataname=dataset,  # 传递数据集名称用于添加模拟节点
            gpu_id=gpu_id
        )
        
        if result['status'] == 'started':
            return jsonify({
                'status': 'success',
                'data': {
                },
                'message': '模型压缩任务已启动，正在后台执行'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': result.get('message', '启动压缩任务失败')
            }), 500
            
    except Exception as e:
        logger.error(f"启动压缩任务异常: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'启动压缩任务失败: {str(e)}'
        }), 500

@compression_bp.route('/api/compression/status/<task_id>', methods=['GET'])
def get_compression_status(task_id):
    """
    获取压缩任务状态
    """
    try:
        result = compression_service.get_compression_status(task_id)
        
        if result['status'] == 'success':
            return jsonify(result)
        else:
            return jsonify(result), 404
            
    except Exception as e:
        logger.error(f"获取压缩状态异常: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'获取压缩状态失败: {str(e)}'
        }), 500

@compression_bp.route('/api/compression/stop/<task_id>', methods=['POST'])
def stop_compression(task_id):
    """
    停止压缩任务
    """
    try:
        result = compression_service.stop_compression(task_id)
        
        if result['status'] == 'success':
            return jsonify(result)
        else:
            return jsonify(result), 400
            
    except Exception as e:
        logger.error(f"停止压缩任务异常: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'停止压缩任务失败: {str(e)}'
        }), 500

@compression_bp.route('/api/compression/tasks', methods=['GET'])
def get_all_tasks():
    """
    获取所有压缩任务
    """
    try:
        result = compression_service.get_all_tasks()
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"获取任务列表异常: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'获取任务列表失败: {str(e)}'
        }), 500

@compression_bp.route('/api/compression/cleanup', methods=['POST'])
def cleanup_tasks():
    """
    清理已完成的旧任务
    """
    try:
        data = request.get_json() or {}
        max_age_hours = data.get('max_age_hours', 24)
        
        compression_service.cleanup_completed_tasks(max_age_hours)
        
        return jsonify({
            'status': 'success',
            'message': f'已清理超过 {max_age_hours} 小时的已完成任务'
        })
        
    except Exception as e:
        logger.error(f"清理任务异常: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'清理任务失败: {str(e)}'
        }), 500

@compression_bp.route('/api/compression/quick-start', methods=['GET'])
def quick_start_compression():
    """
    快速启动压缩任务（使用默认参数）
    """
    try:
        logger.info("快速启动压缩任务")
        
        # 使用默认参数启动,从配置文件获取模型保存路径
        result = compression_service.start_compression(
            config_path='configs/nyud_mt.yml',
            exp='nyud_mt_prune50',
            results_dir=MODEL_SAVE_PATH,
            prune_ratio=0.5,
            prune_scope='all',
            prune_method='l1',
            remove_prune=True,
            nproc_per_node=1,
            dataname=None  # 快速启动不添加模拟节点
        )
        
        if result['status'] == 'started':
            return jsonify({
                'status': 'success',
                'data': {
                    'task_id': result['task_id'],
                    'command': result['command'],
                    'work_dir': result['work_dir']
                },
                'message': '模型压缩任务快速启动成功，正在后台执行'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': result.get('message', '快速启动压缩任务失败')
            }), 500
            
    except Exception as e:
        logger.error(f"快速启动压缩任务异常: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'快速启动压缩任务失败: {str(e)}'
        }), 500

@compression_bp.route('/api/compression/configs', methods=['GET'])
def get_available_configs():
    """
    获取可用的配置文件列表
    """
    try:
        import os
        config_dir = 'FedHCA2/configs'
        
        if not os.path.exists(config_dir):
            return jsonify({
                'status': 'error',
                'message': '配置文件目录不存在'
            }), 404
        
        configs = []
        for file in os.listdir(config_dir):
            if file.endswith('.yml') or file.endswith('.yaml'):
                configs.append(file)
        
        return jsonify({
            'status': 'success',
            'data': {
                'configs': configs,
                'config_dir': config_dir
            },
            'message': '配置文件列表获取成功'
        })
        
    except Exception as e:
        logger.error(f"获取配置文件列表异常: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'获取配置文件列表失败: {str(e)}'
        }), 500

@compression_bp.route('/api/compression/config/<config_name>', methods=['GET'])
def get_config_content(config_name):
    """
    获取配置文件内容
    """
    try:
        import os
        config_path = os.path.join('FedHCA2/configs', config_name)
        
        if not os.path.exists(config_path):
            return jsonify({
                'status': 'error',
                'message': f'配置文件 {config_name} 不存在'
            }), 404
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config_content = f.read()
        
        return jsonify({
            'status': 'success',
            'data': {
                'config_name': config_name,
                'config_path': config_path,
                'config_content': config_content
            },
            'message': '配置文件内容获取成功'
        })
        
    except Exception as e:
        logger.error(f"获取配置文件内容异常: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'获取配置文件内容失败: {str(e)}'
        }), 500