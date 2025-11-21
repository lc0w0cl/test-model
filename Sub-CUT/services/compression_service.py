"""
模型压缩服务 - 负责模型压缩相关功能
"""
import sqlite3
import os
import threading
import subprocess
import sys
import uuid
from datetime import datetime
from config import MODEL_SAVE_PATH

class CompressionService:
    
    def __init__(self):
        # 状态管理：'idle' - 空闲中, 'running' - 运行中, 'completed' - 已完成, 'error' - 出错
        self._status = 'idle'
        self._status_lock = threading.Lock()  # 线程安全锁
        self._current_task_info = None  # 当前任务信息
        self.compression_tasks = {}  # 存储正在运行的压缩任务 {task_id: process}
    

    
    def get_status(self):
        """
        获取当前压缩服务状态
        
        Returns:
            dict: 状态信息
                {
                    'status': str,  # 'idle', 'running', 'completed', 'error'
                    'message': str,  # 状态描述
                    'task_info': dict  # 任务详细信息（可选）
                }
        """
        with self._status_lock:
            status_messages = {
                'idle': '空闲中，可以开始新的压缩任务',
                'running': '正在执行压缩任务...',
                'completed': '压缩任务已完成',
                'error': '压缩任务执行出错'
            }
            
            return {
                'status': self._status,
                'message': status_messages.get(self._status, '未知状态'),
                'task_info': self._current_task_info,
                'can_start_new_task': self._status in ['idle', 'completed', 'error']
            }
    
    def _set_status(self, status, task_info=None):
        """
        设置状态（内部方法）
        
        Args:
            status: 新状态
            task_info: 任务信息
        """
        with self._status_lock:
            self._status = status
            self._current_task_info = task_info
    
    def _get_dataset_from_model(self, model_filename):
        """
        根据模型文件名获取对应的数据集名称
        
        Args:
            model_filename: 模型文件名
            
        Returns:
            str: 数据集名称，如果无法识别则返回None
        """
        if 'nyuv2_3_fin' in model_filename:
            return 'nyuv2_3'
        elif 'baseline_cityscapes' in model_filename:
            return 'cityscapes'
        elif 'taskonomy_base' in model_filename:
            return 'taskonomy'
        return None
    
    def compress_model(self, model_id, compression_rate, compression_type='prune_pt', websocket_service=None):
        with self._status_lock:
            if self._status == 'running':
                return {'status': 'error', 'message': '已有压缩任务正在运行中，请等待完成后再试'}

        task_id = str(uuid.uuid4())
        
        def run_compression(task_id):
            process1 = None
            process2 = None
            try:
                self._set_status('running', {'start_time': datetime.now().isoformat(), 'phase': 'starting', 'task_id': task_id})
                if websocket_service:
                    websocket_service.send_system_message(f"开始模型压缩任务 (ID: {task_id})...", level='info')

                # 获取模型文件名并确定数据集
                model_filename = os.path.basename(model_id)
                dataset = self._get_dataset_from_model(model_filename)
                print('dataset:',dataset)

                # --- 运行 create_pruning.py ---
                self._set_status('running', {'phase': 'creating_pruning'})
                if websocket_service:
                    websocket_service.send_system_message("正在创建剪枝配置...", level='info')
                
                create_pruning_command = [sys.executable, '-u', 'create_pruning.py', '--ratio', str(compression_rate), '--method', compression_type]
                
                # 如果识别到数据集，添加到命令参数中
                if dataset:
                    create_pruning_command.extend(['--dataset', dataset])
                work_dir_create = '/home/bd/data/LJK/Sub-CUT/CUT'
                process1 = subprocess.Popen(create_pruning_command, cwd=work_dir_create, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', bufsize=1)
                self.compression_tasks[task_id] = process1

                for line in iter(process1.stdout.readline, ''):
                    if websocket_service:
                        websocket_service.send_system_message(line.strip(), level='info')
                process1.stdout.close()
                return_code = process1.wait()
                if return_code != 0:
                    raise subprocess.CalledProcessError(return_code, create_pruning_command)

                # --- 运行 train_prune.py ---
                self._set_status('running', {'phase': 'training_pruning'})
                if websocket_service:
                    websocket_service.send_system_message("正在进行剪枝训练...", level='info')

                abs_model_save_path = os.path.abspath(MODEL_SAVE_PATH)
                train_prune_command = [sys.executable, '-u', 'train_prune.py', '--ratio', str(compression_rate), '--method', compression_type, '--dest', abs_model_save_path]
                
                # 如果识别到数据集，添加到train_prune.py命令参数中
                if dataset:
                    train_prune_command.extend(['--dataset', dataset])
                
                work_dir_train = '/home/bd/data/LJK/Sub-CUT/CUT'
                process2 = subprocess.Popen(train_prune_command, cwd=work_dir_train, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', bufsize=1)
                self.compression_tasks[task_id] = process2

                log_path = f"logs/cityscapes/cityscapes_{compression_type}_{compression_rate}.txt"
                full_log_path = os.path.join(work_dir_train, log_path)

                for line in iter(process2.stdout.readline, ''):
                    if websocket_service:
                        websocket_service.send_system_message(line.strip(), level='info')
                process2.stdout.close()
                return_code = process2.wait()
                if return_code != 0:
                    raise subprocess.CalledProcessError(return_code, train_prune_command)

                # --- 任务完成 ---
                self._set_status('completed', {'end_time': datetime.now().isoformat(), 'phase': 'completed'})
                if websocket_service:
                    websocket_service.send_system_message("模型压缩任务已成功完成", level='success')
                    if os.path.exists(full_log_path):
                        with open(full_log_path, 'r', encoding='utf-8') as f:
                            log_content = f.read()
                        websocket_service.send_system_message("--- 训练日志 ---", level='info')
                        websocket_service.send_system_message(log_content, level='info')
                    else:
                        websocket_service.send_system_message(f"警告: 未找到日志文件 {full_log_path}", level='warning')
                
            except (subprocess.CalledProcessError, Exception) as e:
                self._set_status('error', {'error': str(e)})
                if websocket_service:
                    websocket_service.send_system_message(f"模型压缩过程出错: {str(e)}", level='error')
            finally:
                if task_id in self.compression_tasks:
                    del self.compression_tasks[task_id]
                self._set_status('idle')

        threading.Thread(target=run_compression, args=(task_id,), daemon=True).start()
        
        return {
            'status': 'success',
            'message': '模型压缩任务已启动，请通过WebSocket监控进度',
            'task_id': task_id
        }
    
    def stop_compression(self):
        """停止当前正在运行的压缩任务"""
        if not self.compression_tasks:
            self._set_status('idle') # 确保状态一致性
            return {'status': 'error', 'message': '没有正在运行的压缩任务'}

        # 由于一次只运行一个任务，我们可以获取字典中的第一个任务
        task_id = list(self.compression_tasks.keys())[0]
        process = self.compression_tasks.get(task_id)

        if not process:
            # 以防万一字典状态不一致
            self._set_status('idle')
            return {'status': 'error', 'message': '任务进程未找到，但任务记录存在'}

        try:
            process.kill()  # 使用 kill -9 强制终止
            del self.compression_tasks[task_id]
            self._set_status('idle')  # 重置状态
            return {'status': 'success', 'message': f'任务 {task_id} 已被强制停止。'}
        except Exception as e:
            # 即使发生异常，也尝试清理状态
            if task_id in self.compression_tasks:
                del self.compression_tasks[task_id]
            self._set_status('idle')
            return {'status': 'error', 'message': f'停止任务 {task_id} 时发生错误: {str(e)}'}

     
