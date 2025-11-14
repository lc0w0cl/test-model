"""
模型压缩服务 - 负责执行真实的模型压缩任务
"""

import logging
import threading
import subprocess
import os
import random
import yaml
from typing import Dict, Any, Optional
from flask_socketio import SocketIO
import config


class ModelCompressionService:
    """模型压缩状态服务"""
    
    def __init__(self, socketio: Optional[SocketIO] = None):
        self.logger = logging.getLogger(__name__)
        self.socketio = socketio
        self.lock = threading.Lock()
        self.is_compression_running = False
    
    def send_websocket_message(self, message_type: str, content: Any):
        """通过WebSocket发送消息到前端"""
        if self.socketio:
            payload = {
                'data': content
            }
            try:
                # Flask-SocketIO's emit is thread-safe
                self.socketio.emit('workflow_compress', payload)
            except Exception as e:
                self.logger.error(f"WebSocket emit failed: {str(e)}")
    
    def start_compression(self, **kwargs) -> Dict[str, Any]:
        """
        启动模型压缩任务（仅维护状态，不执行实际压缩）
        
        Args:
            **kwargs: 压缩参数
                - config_path: 配置文件路径
                - exp: 实验名称
                - results_dir: 结果目录
                - prune_ratio: 剪枝比例
                - prune_scope: 剪枝范围
                - prune_method: 剪枝方法
                - remove_prune: 是否移除剪枝
                - nproc_per_node: 进程数
                
        Returns:
            dict: 任务信息
        """
        try:
            with self.lock:
                if self.is_compression_running:
                    return {
                        'status': 'error',
                        'message': '已有压缩任务正在运行，请先停止或等待完成'
                    }
                
                # 设置压缩状态
                self.is_compression_running = True
            
            # 发送启动消息
            self.send_websocket_message('info', '启动模型压缩任务')
            
            #设置为test模式，快速返回成功
            kwargs['test_mode'] = config.COMPRESSION_TEST_MODE
            
            # 在后台线程中执行真实压缩任务
            compression_thread = threading.Thread(
                target=self._run_real_compression,
                args=(kwargs,),
                daemon=True
            )
            compression_thread.start()
            
            return {
                'status': 'started',
                'message': '模型压缩任务已启动（模拟模式）'
            }
            
        except Exception as e:
            error_msg = f"启动压缩任务失败: {str(e)}"
            self.logger.error(error_msg)
            return {
                'status': 'error',
                'message': error_msg
            }
    
    def _run_real_compression(self, compression_params: Dict[str, Any]):
        """执行真实的压缩任务"""
        try:
            # 检查是否为测试模式
            test_mode = compression_params.get('test_mode', False)
            
            if test_mode:
                # 测试模式:跳过实际压缩,直接模拟成功
                self._run_test_compression(compression_params)
                return
            
            self.send_websocket_message('info', '开始执行模型压缩任务...')
            
            # 构建命令参数
            config_path = compression_params.get('config_path', 'configs/nyud_mt.yml')
            exp = compression_params.get('exp', 'nyud_mt_prune50')
            results_dir = compression_params.get('results_dir', 'prune_results')
            prune_ratio = compression_params.get('prune_ratio', 0.5)
            prune_scope = compression_params.get('prune_scope', 'all')
            prune_method = compression_params.get('prune_method', 'l1')
            remove_prune = compression_params.get('remove_prune', True)
            nproc_per_node = compression_params.get('nproc_per_node', 1)
            gpu_id = compression_params.get('gpu_id', 0)
            
            # 构建命令
            cmd = [
                'torchrun',
                f'--nproc_per_node={nproc_per_node}',
                'prune_train.py',
                '--config_path', config_path,
                '--exp', exp,
                '--results_dir', results_dir,
                '--prune_ratio', str(prune_ratio),
                '--prune_scope', prune_scope,
                '--prune_method', prune_method
            ]
            
            if remove_prune:
                cmd.append('--remove_prune')

            # 添加max_rounds参数
            if config.COMPRESSION_MAX_ROUNDS > 0:
                cmd.extend(['--max_rounds', str(config.COMPRESSION_MAX_ROUNDS)])
            
            # 设置工作目录
            cwd = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'FedHCA2')
            
            self.send_websocket_message('info', f'执行命令: {" ".join(cmd)}')
            self.send_websocket_message('info', f'工作目录: {cwd}')
            
            # 设置环境变量
            env = os.environ.copy()
            env['CUDA_VISIBLE_DEVICES'] = str(gpu_id)
            self.send_websocket_message('info', f'使用 GPU: {gpu_id}')
            
            # 启动子进程
            process = subprocess.Popen(
                cmd,
                cwd=cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                env=env
            )
            
            # 实时读取输出
            for line in iter(process.stdout.readline, ''):
                # 检查是否还在运行
                with self.lock:
                    if not self.is_compression_running:
                        process.terminate()
                        break
                
                # 去除末尾换行符
                line = line.rstrip()
                if line:
                    # 通过 WebSocket 发送输出
                    if self.socketio:
                        self.socketio.emit('workflow_compress', {'data': line})
                    self.logger.info(f"压缩输出: {line}")
            
            # 等待进程完成
            process.wait()
            
            # 检查返回码
            if process.returncode == 0:
                with self.lock:
                    self.is_compression_running = False
                self.send_websocket_message('success', '模型压缩任务已成功完成')
                self.logger.info("压缩任务成功完成")
                
                # 压缩成功后，添加模拟节点到配置文件
                dataname = compression_params.get('dataname')
                if dataname:
                    self._add_simulation_node(dataname)
            else:
                with self.lock:
                    self.is_compression_running = False
                error_msg = f'压缩任务失败，返回码: {process.returncode}'
                self.send_websocket_message('error', error_msg)
                self.logger.error(error_msg)
                
        except Exception as e:
            with self.lock:
                self.is_compression_running = False
            
            error_msg = f"压缩任务异常: {str(e)}"
            self.send_websocket_message('error', error_msg)
            self.logger.error(f"压缩任务异常: {str(e)}", exc_info=True)
    
    def get_compression_status(self) -> Dict[str, Any]:
        """获取压缩任务状态"""
        with self.lock:
            return {
                'status': 'success',
                'data': {
                    'is_compression_running': self.is_compression_running
                },
                'message': '压缩状态获取成功'
            }
    
    def stop_compression(self) -> Dict[str, Any]:
        """停止压缩任务"""
        try:
            with self.lock:
                if not self.is_compression_running:
                    return {
                        'status': 'error',
                        'message': '没有正在运行的压缩任务'
                    }
                
                self.is_compression_running = False
            
            self.send_websocket_message('info', '压缩任务已停止')
            
            return {
                'status': 'success',
                'data': {
                    'is_compression_running': self.is_compression_running
                },
                'message': '压缩任务已停止'
            }
            
        except Exception as e:
            error_msg = f"停止压缩任务失败: {str(e)}"
            self.logger.error(error_msg)
            return {
                'status': 'error',
                'message': error_msg
            }
    
    def get_compression_state(self) -> Dict[str, Any]:
        """获取压缩状态概览"""
        with self.lock:
            return {
                'is_compression_running': self.is_compression_running
            }
    
    def _add_simulation_node(self, dataname: str):
        """
        在配置文件中添加模拟节点
        
        Args:
            dataname: 数据集名称
        """
        try:
            config_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                'FedHCA2/configs/federated_workflow.yml'
            )
            
            # 读取现有配置
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            # 确保 ST_Datasets 存在
            if 'ST_Datasets' not in config:
                config['ST_Datasets'] = []
            
            # 检查是否已存在相同 dataname 的节点
            existing_nodes = [node for node in config['ST_Datasets'] if node.get('dataname') == dataname]
            if existing_nodes:
                # 节点已存在,随机将一个任务+1
                existing_node = existing_nodes[0]
                task_dict = existing_node.get('task_dict', {})
                
                # 找出所有值为0的任务
                tasks_with_zero = [task for task, value in task_dict.items() if value == 0]
                
                # 如果是pascalcontext数据集,排除depth任务
                if dataname == 'pascalcontext':
                    tasks_with_zero = [task for task in tasks_with_zero if task != 'depth']
                
                if tasks_with_zero:
                    # 优先选择semseg,如果semseg不可用则随机选择其他任务
                    if 'semseg' in tasks_with_zero:
                        random_task = 'semseg'
                    else:
                        random_task = random.choice(tasks_with_zero)
                    task_dict[random_task] = 1
                    existing_node['task_dict'] = task_dict
                    
                    # 写回配置文件
                    with open(config_path, 'w', encoding='utf-8') as f:
                        yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
                    
                    self.logger.info(f"节点 {dataname} 已存在,随机将任务 {random_task} 设置为1")
                    self.send_websocket_message('success', f'节点 {dataname} 已存在,随机将任务 {random_task} 设置为1')
                else:
                    self.logger.info(f"节点 {dataname} 已存在,且所有任务均为1,无需更新")
                    self.send_websocket_message('info', f'节点 {dataname} 已存在,且所有任务均为1')
                
                return
            
            # 节点不存在,创建新节点并优先生成 semseg 任务
            # 如果是pascalcontext数据集,则排除depth任务
            if dataname == 'pascalcontext':
                tasks = ['semseg', 'normals', 'edge']  # semseg优先
            else:
                tasks = ['semseg', 'normals', 'edge', 'depth']  # semseg优先
            
            task_dict = {task: 0 for task in ['depth', 'edge', 'normals', 'semseg']}
            # 优先选择semseg,如果semseg不可用则随机选择其他任务
            selected_task = tasks[0] if 'semseg' in tasks else random.choice(tasks)
            task_dict[selected_task] = 1
            
            # 创建新节点
            new_node = {
                'dataname': dataname,
                'local_epochs': 2,
                'lr': 0.0001,
                'nworkers': 4,
                'optimizer': 'adamw',
                'task_dict': task_dict,
                'tr_batch': 32,
                'val_batch': 4,
                'warmup_epochs': 1,
                'weight_decay': 0.0001
            }
            
            # 添加新节点
            config['ST_Datasets'].append(new_node)
            
            # 写回配置文件
            with open(config_path, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
            
            self.logger.info(f"成功添加模拟节点: {dataname}, task_dict: {task_dict}")
            self.send_websocket_message('success', f'成功添加模拟节点: {dataname}')
            
        except Exception as e:
            error_msg = f"添加模拟节点失败: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            self.send_websocket_message('error', error_msg)
    
    def _run_test_compression(self, compression_params: Dict[str, Any]):
        """
        测试模式:模拟压缩过程,快速返回成功
        
        Args:
            compression_params: 压缩参数
        """
        import time
        
        try:
            self.send_websocket_message('info', '【测试模式】开始模拟压缩任务...')
            
            # 模拟一些压缩步骤
            steps = [
                '初始化模型...',
                '加载数据集...',
                '开始剪枝训练...',
                'Epoch 1/5: Loss: 0.245',
                'Epoch 2/5: Loss: 0.198',
                'Epoch 3/5: Loss: 0.167',
                'Epoch 4/5: Loss: 0.143',
                'Epoch 5/5: Loss: 0.128',
                '保存压缩后的模型...',
                '评估模型性能...'
            ]
            
            for step in steps:
                # 检查是否被停止
                with self.lock:
                    if not self.is_compression_running:
                        self.send_websocket_message('info', '【测试模式】任务已被停止')
                        return
                
                self.send_websocket_message('info', f'【测试模式】{step}')
                time.sleep(0.3)  # 短暂延迟以模拟真实过程
            
            # 模拟成功完成
            with self.lock:
                self.is_compression_running = False
            
            self.send_websocket_message('success', '【测试模式】模型压缩任务已成功完成')
            self.logger.info("【测试模式】压缩任务成功完成")
            
            # 添加模拟节点到配置文件
            dataname = compression_params.get('dataname')
            if dataname:
                self._add_simulation_node(dataname)
            
        except Exception as e:
            with self.lock:
                self.is_compression_running = False
            
            error_msg = f"【测试模式】压缩任务异常: {str(e)}"
            self.send_websocket_message('error', error_msg)
            self.logger.error(error_msg, exc_info=True)