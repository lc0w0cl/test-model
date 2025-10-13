"""
联邦学习路由 - 处理联邦学习相关的HTTP请求
"""

from flask import Blueprint, request, jsonify, render_template
import logging
import yaml
from datetime import datetime
from services.federated_learning_service import FederatedLearningService

# 配置日志
logger = logging.getLogger(__name__)

# 创建 Blueprint
federated_learning_bp = Blueprint('federated_learning_bp', __name__)

# 全局变量，用于存储服务实例和进程引用
federated_service = None
is_federated_learning_running = False
current_federation_process = None  # 存储当前运行的进程
federation_thread = None  # 存储当前运行的线程

def create_federated_learning_blueprint(service_instance: FederatedLearningService):
    """
    创建并配置联邦学习蓝图的工厂函数
    """
    global federated_service
    federated_service = service_instance
    return federated_learning_bp

@federated_learning_bp.route('/api/federated-learning/status', methods=['GET'])
def get_federated_learning_status():
    """查询联邦学习状态"""
    global is_federated_learning_running
    return jsonify({
        'status': 'success',
        'data': {
            'is_running': is_federated_learning_running,
            'timestamp': datetime.now().isoformat()
        },
        'message': '联邦学习状态查询成功'
    })

@federated_learning_bp.route('/api/federated-learning/stop', methods=['POST'])
def stop_federated_learning():
    """停止联邦学习"""
    global is_federated_learning_running, current_federation_process, federation_thread
    try:
        if not is_federated_learning_running:
            return jsonify({
                'status': 'error',
                'message': '联邦学习当前未在运行'
            }), 400
        
        # 设置服务层的停止标志，中断输出读取循环
        federated_service.should_stop = True
        logger.info("已设置停止标志")
        
        # 终止正在运行的进程及其所有子进程
        terminated = False
        if current_federation_process:
            import os
            import signal
            
            try:
                # 先关闭进程的输出管道，中断读取循环
                if current_federation_process.stdout:
                    try:
                        current_federation_process.stdout.close()
                    except:
                        pass
                if current_federation_process.stderr:
                    try:
                        current_federation_process.stderr.close()
                    except:
                        pass
                
                # 获取进程组ID并终止整个进程组（包括所有子进程）
                try:
                    pgid = os.getpgid(current_federation_process.pid)
                    logger.info(f"终止进程组 {pgid}")
                    
                    # 发送SIGTERM信号到整个进程组
                    os.killpg(pgid, signal.SIGTERM)
                    logger.info("已发送SIGTERM信号到进程组")
                    
                    # 等待进程终止（最多3秒）
                    try:
                        current_federation_process.wait(timeout=3)
                        terminated = True
                        logger.info("进程组已优雅终止")
                    except:
                        # 如果超时，发送SIGKILL强制终止
                        logger.warning("优雅终止超时，发送SIGKILL")
                        os.killpg(pgid, signal.SIGKILL)
                        try:
                            current_federation_process.wait(timeout=2)
                            terminated = True
                            logger.info("进程组已强制终止")
                        except:
                            logger.error("进程组未能完全终止")
                            
                except (ProcessLookupError, PermissionError, AttributeError) as e:
                    # 如果进程组操作失败，回退到单进程终止
                    logger.warning(f"进程组终止失败 ({str(e)})，尝试单进程终止")
                    current_federation_process.terminate()
                    try:
                        current_federation_process.wait(timeout=3)
                        terminated = True
                        logger.info("单进程已优雅终止")
                    except:
                        current_federation_process.kill()
                        current_federation_process.wait(timeout=2)
                        terminated = True
                        logger.info("单进程已强制终止")
                    
            except Exception as e:
                logger.error(f"终止进程时出错: {str(e)}")
        
        # 额外的清理：强制终止所有相关的Python进程
        try:
            import subprocess as sp
            # 查找并终止所有包含train.py或torchrun的进程
            logger.info("执行额外清理：查找并终止相关进程")
            
            # 方法1: 使用pkill终止torchrun相关进程
            try:
                sp.run(['pkill', '-9', '-f', 'torchrun.*train.py'],
                       stderr=sp.DEVNULL, timeout=2)
                logger.info("已执行pkill清理torchrun进程")
            except:
                pass
            
            # 方法2: 释放端口29500（PyTorch默认分布式端口）
            try:
                sp.run(['fuser', '-k', '29500/tcp'],
                       stderr=sp.DEVNULL, timeout=2)
                logger.info("已释放端口29500")
            except:
                pass
            
            # 方法3: 查找并kill占用端口的进程
            try:
                result = sp.run(['lsof', '-ti', ':29500'],
                               capture_output=True, text=True, timeout=2)
                if result.stdout.strip():
                    pids = result.stdout.strip().split('\n')
                    for pid in pids:
                        try:
                            sp.run(['kill', '-9', pid], timeout=1)
                            logger.info(f"已终止占用端口29500的进程: {pid}")
                        except:
                            pass
            except:
                pass
                
        except Exception as e:
            logger.warning(f"额外清理过程出错: {str(e)}")
        
        # 等待训练线程结束（最多2秒）
        if federation_thread and federation_thread.is_alive():
            federation_thread.join(timeout=2)
            if federation_thread.is_alive():
                logger.warning("训练线程未能及时结束")
        
        # 清除服务中的进程引用
        if federated_service.current_process == current_federation_process:
            federated_service.current_process = None
        
        # 重置状态
        is_federated_learning_running = False
        current_federation_process = None
        federation_thread = None
        
        # 发送停止消息到WebSocket
        try:
            federated_service.send_websocket_message_sync('info', '联邦学习已被手动停止')
        except:
            pass
        
        return jsonify({
            'status': 'success',
            'data': {
                'is_running': is_federated_learning_running,
                'process_terminated': terminated,
                'timestamp': datetime.now().isoformat()
            },
            'message': '联邦学习已停止' if terminated else '联邦学习状态已重置'
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'停止联邦学习失败: {str(e)}'
        }), 500

@federated_learning_bp.route('/api/federated-learning/start', methods=['POST'])
def start_federated_learning():
    """启动联邦学习"""
    global is_federated_learning_running
    try:
        # 检查是否已经在运行
        if is_federated_learning_running:
            return jsonify({
                'status': 'error',
                'message': '联邦学习已在运行中，请先停止当前任务'
            }), 400
        
        data = request.get_json() if request.get_json() else {}
        federation_config = data.get('federation_config')
        participants = data.get('participants')
        
        # 支持自定义参数
        config_path = data.get('config_path', 'configs/pascal_st_ss_first.yml')
        exp_name = data.get('exp', 'pascal_st_ss_first')
        results_dir = data.get('results_dir', 'results')
        nproc_per_node = data.get('nproc_per_node', 1)
        
        # 异步启动联邦学习，立即返回
        import threading
        
        def run_federation():
            global is_federated_learning_running, current_federation_process
            try:
                process, result = federated_service.start_federation(
                    federation_config=federation_config,
                    participants=participants,
                    config_path=config_path,
                    exp=exp_name,
                    results_dir=results_dir,
                    nproc_per_node=nproc_per_node
                )
                # 保存进程引用
                current_federation_process = process
                logger.info(f"联邦学习任务完成: {result}")
            except Exception as e:
                logger.error(f"联邦学习任务异常: {str(e)}")
            finally:
                # 任务完成后重置状态
                is_federated_learning_running = False
                current_federation_process = None
        
        # 在后台线程中启动联邦学习
        federation_thread = threading.Thread(target=run_federation, daemon=True)
        federation_thread.start()
        
        # 更新全局状态并立即返回
        is_federated_learning_running = True
        
        return jsonify({
            'status': 'success',
            'data': {
                'status': 'started',
                'config_path': config_path,
                'exp_name': exp_name,
                'results_dir': results_dir,
                'nproc_per_node': nproc_per_node,
                'participants_count': len(participants) if participants else 0
            },
            'message': '联邦学习启动成功，正在后台运行'
        })
            
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'联邦学习启动失败: {str(e)}'
        }), 500

@federated_learning_bp.route('/api/federated-learning/quick-start', methods=['GET'])
def quick_start_federated_learning():
    """快速启动联邦学习接口（使用默认参数）"""
    global is_federated_learning_running
    try:
        # 检查是否已经在运行
        if is_federated_learning_running:
            return jsonify({
                'status': 'error',
                'message': '联邦学习已在运行中，请先停止当前任务'
            }), 400
        
        # 异步启动联邦学习，立即返回
        import threading
        
        def run_federation():
            global is_federated_learning_running, current_federation_process
            try:
                process, result = federated_service.start_federation()
                # 保存进程引用
                current_federation_process = process
                logger.info(f"联邦学习任务完成: {result}")
            except Exception as e:
                logger.error(f"联邦学习任务异常: {str(e)}")
            finally:
                # 任务完成后重置状态
                is_federated_learning_running = False
                current_federation_process = None
        
        # 在后台线程中启动联邦学习
        federation_thread = threading.Thread(target=run_federation, daemon=True)
        federation_thread.start()
        
        # 更新全局状态并立即返回
        is_federated_learning_running = True
        
        return jsonify({
            'status': 'success',
            'data': {
                'status': 'started',
                'config_path': 'configs/pascal_st_ss.yml',
                'exp_name': 'pascal_st_ss',
                'results_dir': 'results',
                'nproc_per_node': 1
            },
            'message': '联邦学习快速启动成功，正在后台运行'
        })
            
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'联邦学习快速启动失败: {str(e)}'
        }), 500

@federated_learning_bp.route('/api/federated-learning/add-participant', methods=['POST'])
def add_federated_participant():
    """添加联邦学习参与者接口"""
    try:
        data = request.get_json()
        dataname = data.get('dataname')
        task = data.get('task')
        
        if not dataname or not task:
            return jsonify({
                'status': 'error',
                'message': '缺少必要参数: dataname和task'
            }), 400
        
        result = federated_service.add_participant(dataname, task)
        return jsonify({
            'status': 'success',
            'data': result,
            'message': f'成功添加参与者: {dataname} - {task}'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'添加参与者失败: {str(e)}'
        }), 500

@federated_learning_bp.route('/api/federated-learning/status/<federation_id>', methods=['GET'])
def get_federation_status(federation_id):
    """获取指定联邦学习任务状态"""
    try:
        status = federated_service.get_federation_status(federation_id)
        return jsonify({
            'status': 'success',
            'data': status,
            'message': '联邦学习状态获取成功'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'获取联邦学习状态失败: {str(e)}'
        }), 500

@federated_learning_bp.route('/api/federated-learning/config', methods=['GET'])
def get_federation_config():
    """获取联邦学习配置文件内容"""
    try:
        config_path = 'FedHCA2/configs/pascal_st_ss_first.yml'
        with open(config_path, 'r', encoding='utf-8') as f:
            config_content = f.read()
        
        return jsonify({
            'status': 'success',
            'data': {
                'config_path': config_path,
                'config_content': config_content
            },
            'message': '配置文件获取成功'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'获取配置文件失败: {str(e)}'
        }), 500

@federated_learning_bp.route('/api/federated-learning/participants', methods=['GET'])
def get_federated_participants():
    """获取联邦学习参与者列表"""
    try:
        participants = federated_service.get_participants()
        return jsonify({
            'status': 'success',
            'data': participants,
            'message': '参与者列表获取成功'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'获取参与者列表失败: {str(e)}'
        }), 500

@federated_learning_bp.route('/api/federated-learning/remove-participant', methods=['POST'])
def remove_federated_participant():
    """移除联邦学习参与者接口"""
    try:
        data = request.get_json()
        dataname = data.get('dataname')
        task = data.get('task')
        
        if not dataname or not task:
            return jsonify({
                'status': 'error',
                'message': '缺少必要参数: dataname和task'
            }), 400
        
        result = federated_service.remove_participant(dataname, task)
        return jsonify({
            'status': 'success',
            'data': result,
            'message': f'成功移除参与者: {dataname} - {task}'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'移除参与者失败: {str(e)}'
        }), 500

@federated_learning_bp.route('/federated-test')
def federated_test():
    """联邦学习参与者管理页面"""
    return render_template('federated_test.html')

@federated_learning_bp.route('/api/workflow/federation/participants', methods=['GET'])
def get_workflow_federation_participant():
    """获取联邦学习工作流参与者列表（从配置文件读取）"""
    config_path = 'FedHCA2/configs/pascal_st_ss_first workflow.yml'
    
    try:
        # 读取配置文件
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        participants = []
        total_participants = 0
        
        # 遍历所有数据集
        for dataset in config.get('ST_Datasets', []):
            if isinstance(dataset, dict):
                dataname = dataset.get('dataname', 'unknown')
                task_dict = dataset.get('task_dict', {})
                
                # 统计每个任务的参与者数量
                dataset_participants = []
                for task, count in task_dict.items():
                    if isinstance(count, int) and count > 0:
                        dataset_participants.append({
                            'task': task,
                            'count': count
                        })
                        total_participants += count
                
                if dataset_participants:
                    participants.append({
                        'dataname': dataname,
                        'tasks': dataset_participants,
                        'total_count': sum(p['count'] for p in dataset_participants)
                    })
        
        result_data = {
            'participants': participants,
            'total_participants': total_participants,
            'datasets_count': len(participants)
        }
        
        return jsonify({
            'status': 'success',
            'data': result_data,
            'message': '工作流参与者列表获取成功'
        })
        
    except FileNotFoundError:
        return jsonify({
            'status': 'error',
            'message': f'配置文件 {config_path} 不存在'
        }), 404
    except yaml.YAMLError as e:
        return jsonify({
            'status': 'error',
            'message': f'YAML文件解析错误: {str(e)}'
        }), 500
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'获取工作流参与者列表失败: {str(e)}'
        }), 500