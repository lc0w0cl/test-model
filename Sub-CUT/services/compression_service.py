"""
模型压缩服务 - 负责模型压缩相关功能
"""
import sqlite3
import os
import threading
from datetime import datetime
from CUT import create_pruning, train_prune
from config import MODEL_SAVE_PATH

class CompressionService:
    
    def __init__(self):
        # 状态管理：'idle' - 空闲中, 'running' - 运行中, 'completed' - 已完成, 'error' - 出错
        self._status = 'idle'
        self._status_lock = threading.Lock()  # 线程安全锁
        self._current_task_info = None  # 当前任务信息
    

    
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
    
    def compress_model(self, model_id,compression_rate, compression_type='prune_pt', websocket_service=None):
        """
        异步压缩模型
        
        Args:
            websocket_service: WebSocket服务实例，用于发送进度消息
            
        Returns:
            dict: 立即返回任务启动状态
                {
                    'status': 'success',
                    'message': '模型压缩任务已启动，请通过WebSocket监控进度',
                    'task_id': str  # 任务ID（可选）
                }
        """
        
        # 检查是否可以开始新任务
        with self._status_lock:
            if self._status == 'running':
                return {
                    'status': 'error',
                    'message': '已有压缩任务正在运行中，请等待完成后再试'
                }
        
        def run_compression():
            """在后台线程中执行压缩任务"""
            try:
                # 设置状态为运行中
                self._set_status('running', {
                    'start_time': datetime.now().isoformat(),
                    'phase': 'starting'
                })
                
                if websocket_service:
                    websocket_service.send_system_message(
                        "开始模型压缩任务...", 
                        level='info'
                    )
                
                # 执行剪枝创建
                self._set_status('running', {
                    'start_time': datetime.now().isoformat(),
                    'phase': 'creating_pruning'
                })
                
                if websocket_service:
                    websocket_service.send_system_message(
                        "正在创建剪枝配置...", 
                        level='info'
                    )

                
                create_pruning.main(ratio=compression_rate, method=compression_type, websocket_service=websocket_service)
                
                # 执行剪枝训练
                self._set_status('running', {
                    'start_time': datetime.now().isoformat(),
                    'phase': 'training_pruning'
                })
                
                if websocket_service:
                    websocket_service.send_system_message(
                        "正在进行剪枝训练...", 
                        level='info'
                    )
                
                result = train_prune.main(ratio=compression_rate, method=compression_type, dest=MODEL_SAVE_PATH, websocket_service=websocket_service)
                
                # 设置状态为完成
                self._set_status('completed', {
                    'start_time': datetime.now().isoformat(),
                    'end_time': datetime.now().isoformat(),
                    'phase': 'completed',
                    'result': result
                })
                
                # 完成消息
                if websocket_service:
                    websocket_service.send_system_message(
                        "模型压缩任务完成！", 
                        level='success'
                    )
                    
                return result
                
            except Exception as e:
                # 设置状态为错误
                self._set_status('error', {
                    'start_time': datetime.now().isoformat(),
                    'end_time': datetime.now().isoformat(),
                    'phase': 'error',
                    'error': str(e)
                })
                
                if websocket_service:
                    websocket_service.send_system_message(
                        f"模型压缩过程出错: {str(e)}", 
                        level='error'
                    )
                raise e
        
        # 在后台线程中运行压缩任务
        threading.Thread(target=run_compression, daemon=True).start()
        
        # 立即返回成功状态
        return {
            'status': 'success',
            'message': '模型压缩任务已启动，请通过WebSocket监控进度'
        }

     
