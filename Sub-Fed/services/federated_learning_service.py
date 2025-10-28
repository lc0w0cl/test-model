"""
联邦学习服务 - 中转服务
"""

import logging
import os
import yaml
import asyncio
import json
import subprocess
import signal
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime
import sys

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DEFAULT_GPU_ID, FEDERATION_TEST_MODE

class FederatedLearningService:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.websocket_callback: Optional[Callable] = None
        self.current_process = None  # 存储当前运行的进程
        self.test_process = None  # 存储测试进程
    
    def set_websocket_callback(self, callback: Callable):
        """设置WebSocket回调函数用于发送实时输出"""
        self.websocket_callback = callback
    
    async def send_websocket_message(self, message_type: str, content: str):
        """通过WebSocket发送消息到前端 - 简化格式"""
        if self.websocket_callback:
            # 直接发送简化的消息格式
            message = {
                'type': message_type,
                'content': content,
                'timestamp': datetime.now().isoformat()
            }
            try:
                await self.websocket_callback(json.dumps(message))
            except Exception as e:
                self.logger.error(f"WebSocket发送失败: {str(e)}")
    
    def send_websocket_message_sync(self, message_type: str, content: str):
        """同步方式发送WebSocket消息 - 简化格式"""
        if self.websocket_callback:
            # 直接发送简化的消息格式（只保留必要字段）
            message = {
                'type': message_type,
                'content': content,
                'timestamp': datetime.now().isoformat()
            }
            try:
                # 简化的同步调用
                import asyncio
                import threading
                
                def run_callback():
                    try:
                        # 创建新的事件循环
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        loop.run_until_complete(self.websocket_callback(json.dumps(message)))
                        loop.close()
                    except Exception as e:
                        self.logger.error(f"WebSocket发送失败: {str(e)}")
                
                # 直接在新线程中运行
                thread = threading.Thread(target=run_callback, daemon=True)
                thread.start()
                    
            except Exception as e:
                self.logger.error(f"WebSocket发送失败: {str(e)}")

    def _cleanup_occupied_ports(self):
        """清理占用的分布式训练端口"""
        ports_to_clean = [29500, 29501, 29502, 29503]  # PyTorch分布式常用端口
        
        for port in ports_to_clean:
            try:
                # 使用lsof查找占用端口的进程
                result = subprocess.run(
                    ['lsof', '-ti', f':{port}'],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                if result.stdout.strip():
                    pids = result.stdout.strip().split('\n')
                    for pid in pids:
                        try:
                            subprocess.run(['kill', '-9', pid], timeout=1)
                            self.logger.info(f"已终止占用端口{port}的进程: {pid}")
                        except:
                            pass
            except:
                pass
    
    def kill_process(self):
        """直接终止当前运行的进程"""
        if self.current_process:
            try:
                pgid = os.getpgid(self.current_process.pid)
                os.killpg(pgid, signal.SIGKILL)
                self.logger.info(f"进程组 {pgid} 已终止")
            except (ProcessLookupError, AttributeError):
                try:
                    self.current_process.kill()
                    self.logger.info(f"进程 {self.current_process.pid} 已终止")
                except:
                    pass
            finally:
                self.current_process = None
    
    def _generate_test_logs(self):
        """生成模拟的训练日志"""
        import time
        test_logs = [
            ("初始化联邦学习环境...", 0.5),
            ("加载配置文件成功", 0.3),
            ("初始化模型...", 0.5),
            ("模型初始化完成", 0.3),
            ("开始联邦学习训练...", 0.5),
            ("Epoch 1/10: 正在训练第1个epoch", 1.0),
            ("100%|████████████████████████| 100/100 [00:30<00:00, 3.33it/s]", 0.5),
            ("Epoch 1完成 - 平均损失: 0.8234", 0.5),
            ("Epoch 2/10: 正在训练第2个epoch", 1.0),
            ("100%|████████████████████████| 100/100 [00:30<00:00, 3.33it/s]", 0.5),
            ("Epoch 2完成 - 平均损失: 0.7156", 0.5),
            ("Epoch 3/10: 正在训练第3个epoch", 1.0),
            ("100%|████████████████████████| 100/100 [00:30<00:00, 3.33it/s]", 0.5),
            ("Epoch 3完成 - 平均损失: 0.6234", 0.5),
            ("Epoch 4/10: 正在训练第4个epoch", 1.0),
            ("100%|████████████████████████| 100/100 [00:30<00:00, 3.33it/s]", 0.5),
            ("Epoch 4完成 - 平均损失: 0.5643", 0.5),
            ("Epoch 5/10: 正在训练第5个epoch", 1.0),
            ("100%|████████████████████████| 100/100 [00:30<00:00, 3.33it/s]", 0.5),
            ("Epoch 5完成 - 平均损失: 0.5123", 0.5),
            ("模型聚合...", 0.5),
            ("聚合完成", 0.3),
            ("保存模型检查点...", 0.5),
            ("检查点保存完成", 0.3),
            ("联邦学习训练完成", 0.5),
            ("训练总耗时: 2分30秒", 0.0)
        ]
        
        for log_msg, delay in test_logs:
            self.logger.info(f"[测试模式] {log_msg}")
            self.send_websocket_message_sync('output', log_msg)
            time.sleep(delay)
    
    def start_federation(self, config_path, **kwargs):
        """
        启动联邦学习 - 执行训练命令
        
        在测试模式下，使用模拟日志代替实际训练
        
        Args:
            federation_config: 联邦配置 (可选)
            **kwargs: 其他参数
            
        Returns:
            tuple: (进程对象, 执行结果字典)
        """
        try:
            # 获取配置参数
            config_path = kwargs.get('config_path', config_path)
            exp_name = kwargs.get('exp', 'pascal_st_ss')
            results_dir = kwargs.get('results_dir', 'results')
            nproc_per_node = kwargs.get('nproc_per_node', 1)
            work_dir = 'FedHCA2'
            gpu_id = kwargs.get('gpu_id', DEFAULT_GPU_ID)
            
            # 检查是否为测试模式
            if FEDERATION_TEST_MODE:
                self.logger.info("[测试模式] 启动联邦学习（模拟模式）")
                self.send_websocket_message_sync('info', "[测试模式] 启动联邦学习（模拟模式）")
                self.send_websocket_message_sync('info', f"[测试模式] 配置路径: {config_path}")
                self.send_websocket_message_sync('info', f"[测试模式] 工作目录: {work_dir}")
                self.send_websocket_message_sync('info', f"[测试模式] 使用GPU: {gpu_id}")
                
                # 生成并输出模拟日志
                self._generate_test_logs()
                
                # 执行测试（_run_test 不跳过）
                self.logger.info("[测试模式] 开始执行模型测试...")
                self.send_websocket_message_sync('info', "[测试模式] 开始执行模型测试...")
                
                test_result = self._run_test(
                    exp_name=exp_name,
                    results_dir=results_dir,
                    gpu_id=gpu_id,
                    work_dir=work_dir
                )
                
                self.logger.info("[测试模式] 联邦学习模拟训练完成")
                self.send_websocket_message_sync('success', '[测试模式] 联邦学习模拟训练已完成')
                
                return (None, {
                    'status': 'completed',
                    'mode': 'test',
                    'config_path': config_path,
                    'exp_name': exp_name,
                    'results_dir': results_dir,
                    'message': '[测试模式] 联邦学习模拟训练已完成',
                    'test_result': test_result
                })
            
            # 正常模式：执行实际训练
            # 检查并清理占用的端口
            self.logger.info("检查并清理占用的端口")
            self._cleanup_occupied_ports()
            
            # 切换到FedHCA2目录
            
            # 设置 CUDA_VISIBLE_DEVICES 环境变量
            env = os.environ.copy()
            env['CUDA_VISIBLE_DEVICES'] = str(gpu_id)
            
            command = [
                'torchrun',
                f'--nproc_per_node={nproc_per_node}',
                'train.py',
                '--config_path', config_path,
                '--exp', exp_name,
                '--results_dir', results_dir
            ]
            
            self.logger.info(f"启动联邦学习训练: {' '.join(command)}")
            self.logger.info(f"工作目录: {work_dir}")
            self.logger.info(f"使用 GPU: {gpu_id}")
            
            # 发送启动消息到前端
            self.send_websocket_message_sync('info', f"启动联邦学习训练: {' '.join(command)}")
            self.send_websocket_message_sync('info', f"工作目录: {work_dir}")
            self.send_websocket_message_sync('info', f"使用 GPU: {gpu_id}")
            
            # 在当前线程中执行训练
            try:
                import select
                import sys
                
                # 创建进程，合并stderr到stdout以捕获所有输出(包括进度条)
                process = subprocess.Popen(
                    command,
                    cwd=work_dir,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,  # 合并stderr到stdout以捕获所有输出
                    text=True,
                    bufsize=0,  # 无缓冲以实时捕获输出
                    universal_newlines=True,
                    env=env,  # 传入包含 CUDA_VISIBLE_DEVICES 的环境变量
                    preexec_fn=os.setpgrp if hasattr(os, 'setpgrp') else None  # 使用setpgrp创建进程组
                )
                
                # 保存进程引用
                self.current_process = process
                
                # 实时输出日志，包括进度条
                if process.stdout:
                    output_buffer = ""
                    while True:
                        # 检查进程是否结束
                        if process.poll() is not None:
                            # 读取剩余输出
                            remaining = process.stdout.read()
                            if remaining:
                                output_buffer += remaining
                                # 处理最后的输出
                                lines = output_buffer.split('\n')
                                for line in lines:
                                    if line.strip():
                                        self.logger.info(line.strip())
                                        self.send_websocket_message_sync('output', line.strip())
                            break
                        
                        # 尝试读取输出
                        try:
                            if sys.platform != 'win32':
                                # Unix系统使用select
                                ready, _, _ = select.select([process.stdout], [], [], 0.1)
                                if ready:
                                    char = process.stdout.read(1)
                                    if char:
                                        output_buffer += char
                                        # 处理回车符（进度条更新）
                                        if char == '\r':
                                            # 输出当前行（进度条）
                                            current_line = output_buffer.split('\n')[-1].replace('\r', '')
                                            if current_line.strip():
                                                self.logger.info(current_line.strip())
                                                self.send_websocket_message_sync('progress', current_line.strip())
                                            # 清除当前行缓冲
                                            lines = output_buffer.split('\n')
                                            if len(lines) > 1:
                                                output_buffer = '\n'.join(lines[:-1]) + '\n'
                                            else:
                                                output_buffer = ""
                                        elif char == '\n':
                                            # 处理完整行
                                            lines = output_buffer.split('\n')
                                            for line in lines[:-1]:  # 除了最后一个空行
                                                if line.strip() and not line.endswith('\r'):
                                                    self.logger.info(line.strip())
                                                    self.send_websocket_message_sync('output', line.strip())
                                            output_buffer = lines[-1] if lines else ""
                            else:
                                # Windows系统的处理方式
                                char = process.stdout.read(1)
                                if char:
                                    output_buffer += char
                                    if char in ['\r', '\n']:
                                        line = output_buffer.strip()
                                        if line:
                                            if '\r' in output_buffer and char == '\r':
                                                self.logger.info(line)
                                                self.send_websocket_message_sync('progress', line)
                                            else:
                                                self.logger.info(line)
                                                self.send_websocket_message_sync('output', line)
                                        output_buffer = ""
                        except:
                            # 如果select失败，回退到readline方式
                            try:
                                if process.stdout:
                                    output = process.stdout.readline()
                                    if output:
                                        self.logger.info(output.strip())
                                        self.send_websocket_message_sync('output', output.strip())
                            except:
                                pass
                
                # 等待进程完成并获取最终结果
                # 添加超时检查（2小时），避免进程被hold
                try:
                    return_code = process.wait(timeout=7200)
                except subprocess.TimeoutExpired:
                    self.logger.warning("进程运行超时，强制终止")
                    self.kill_process()
                    return_code = -1
                
                # 清除进程引用
                self.current_process = None
                
                if return_code == 0:
                    self.logger.info("联邦学习训练完成")
                    self.send_websocket_message_sync('success', '联邦学习训练已完成')
                    
                    # 训练完成后自动执行测试
                    self.logger.info("开始执行模型测试...")
                    self.send_websocket_message_sync('info', '开始执行模型测试...')
                    
                    test_result = self._run_test(
                        exp_name=exp_name,
                        results_dir=results_dir,
                        gpu_id=gpu_id,
                        work_dir=work_dir
                    )
                    
                    return (process, {
                        'status': 'completed',
                        'command': ' '.join(command),
                        'work_dir': work_dir,
                        'config_path': config_path,
                        'exp_name': exp_name,
                        'results_dir': results_dir,
                        'message': '联邦学习训练已完成',
                        'test_result': test_result
                    })
                else:
                    stderr_output = ""
                    if process.stderr:
                        stderr_output = process.stderr.read()
                    error_msg = f"训练失败，返回码: {return_code}"
                    self.logger.error(error_msg)
                    self.logger.error(f"错误输出: {stderr_output}")
                    self.send_websocket_message_sync('error', error_msg)
                    if stderr_output:
                        self.send_websocket_message_sync('error', f"错误输出: {stderr_output}")
                    return (process, {
                        'status': 'failed',
                        'command': ' '.join(command),
                        'work_dir': work_dir,
                        'return_code': return_code,
                        'error_output': stderr_output,
                        'message': f'联邦学习训练失败，返回码: {return_code}'
                    })
                    
            except Exception as e:
                error_msg = f"训练执行异常: {str(e)}"
                self.logger.error(error_msg)
                self.send_websocket_message_sync('error', error_msg)
                self.current_process = None
                return (None, {
                    'status': 'error',
                    'message': error_msg
                })
            
        except Exception as e:
            error_msg = f"启动联邦学习失败: {str(e)}"
            self.logger.error(error_msg)
            self.send_websocket_message_sync('error', error_msg)
            return (None, {
                'status': 'error',
                'message': error_msg
            })

    def stop_federation(self, federation_id, **kwargs):
        """
        停止联邦学习 - 中转接口
        
        Args:
            federation_id: 联邦ID
            **kwargs: 其他参数
            
        Returns:
            dict: 中转结果
        """
        return {
            'status': 'forwarded',
            'federation_id': federation_id,
            'message': '联邦学习停止请求已转发到实际服务'
        }
    
    def add_participant(self, dataname: str, task: str, **kwargs):
        """
        添加联邦学习参与者，修改配置文件
        
        Args:
            dataname: 数据集名称
            task: 任务名称
            **kwargs: 其他参数
            
        Returns:
            dict: 添加结果
        """
        config_path = 'FedHCA2/configs/federated.yml'
        
        try:
            # 读取现有配置
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            # 查找是否已存在该数据集
            dataset_found = False
            for dataset in config['ST_Datasets']:
                if isinstance(dataset, dict) and dataset.get('dataname') == dataname:
                    # 数据集已存在，增加对应任务的值
                    task_dict = dataset.get('task_dict', {})
                    if isinstance(task_dict, dict):
                        if task in task_dict:
                            task_dict[task] = task_dict[task] + 1
                        else:
                            task_dict[task] = 1
                        dataset['task_dict'] = task_dict
                    dataset_found = True
                    break
            
            # 如果数据集不存在，创建新的数据集节点
            if not dataset_found:
                new_dataset = {
                    'dataname': dataname,
                    'local_epochs': 2,
                    'tr_batch': 32,
                    'val_batch': 4,
                    'nworkers': 4,
                    'optimizer': 'adamw',
                    'lr': 0.0001,
                    'weight_decay': 0.0001,
                    'warmup_epochs': 1,
                    'task_dict': {
                        'semseg': 0,
                        'normals': 0,
                        'edge': 0,
                        'depth': 0
                    }
                }
                # 设置指定任务的值为1
                new_dataset['task_dict'][task] = 1
                config['ST_Datasets'].append(new_dataset)
            
            # 写回配置文件
            with open(config_path, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, default_flow_style=False, allow_unicode=True, indent=2)
            
            self.logger.info(f"成功添加参与者: {dataname} - {task}")
            
            return {
                'dataname': dataname,
                'task': task,
                'action': 'updated' if dataset_found else 'created',
                'config_updated': True
            }
            
        except FileNotFoundError:
            raise ValueError(f"配置文件 {config_path} 不存在")
        except yaml.YAMLError as e:
            raise ValueError(f"YAML文件解析错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"更新配置文件失败: {str(e)}")
    
    def get_participants(self) -> Dict[str, Any]:
        """
        获取联邦学习参与者列表
        
        Returns:
            dict: 参与者列表信息
        """
        config_path = 'FedHCA2/configs/federated.yml'
        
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
            
            return {
                'participants': participants,
                'total_participants': total_participants,
                'datasets_count': len(participants)
            }
            
        except FileNotFoundError:
            raise ValueError(f"配置文件 {config_path} 不存在")
        except yaml.YAMLError as e:
            raise ValueError(f"YAML文件解析错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"获取参与者列表失败: {str(e)}")
    
    def remove_participant(self, dataname: str, task: str, config_type: str = 'default') -> Dict[str, Any]:
        """
        移除联邦学习参与者，修改配置文件
        
        Args:
            dataname: 数据集名称
            task: 任务名称
            config_type: 配置类型，'workflow' 表示使用 federated_workflow.yml，其他值使用 federated.yml
            
        Returns:
            dict: 移除结果
        """
        # 根据配置类型选择配置文件
        if config_type == 'workflow':
            config_path = 'FedHCA2/configs/federated_workflow.yml'
        else:
            config_path = 'FedHCA2/configs/federated.yml'
        
        try:
            # 读取现有配置
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            # 查找对应的数据集
            dataset_found = False
            dataset_removed = False
            
            for i, dataset in enumerate(config['ST_Datasets']):
                if isinstance(dataset, dict) and dataset.get('dataname') == dataname:
                    dataset_found = True
                    task_dict = dataset.get('task_dict', {})
                    
                    if isinstance(task_dict, dict) and task in task_dict:
                        current_count = task_dict[task]
                        if isinstance(current_count, int) and current_count > 0:
                            # 减少任务参与者数量
                            task_dict[task] = current_count - 1
                            dataset['task_dict'] = task_dict
                            
                            # 检查是否所有任务的参与者数量都为0
                            all_zero = all(count == 0 for count in task_dict.values() if isinstance(count, int))
                            
                            if all_zero:
                                # 如果所有任务参与者都为0，移除整个数据集节点
                                config['ST_Datasets'].pop(i)
                                dataset_removed = True
                            
                            # 写回配置文件
                            with open(config_path, 'w', encoding='utf-8') as f:
                                yaml.dump(config, f, default_flow_style=False, allow_unicode=True, indent=2)
                            
                            self.logger.info(f"成功移除参与者: {dataname} - {task}")
                            
                            return {
                                'dataname': dataname,
                                'task': task,
                                'action': 'dataset_removed' if dataset_removed else 'participant_removed',
                                'remaining_count': 0 if dataset_removed else task_dict[task],
                                'config_updated': True
                            }
                        else:
                            raise ValueError(f"任务 {task} 在数据集 {dataname} 中没有参与者可移除")
                    else:
                        raise ValueError(f"任务 {task} 在数据集 {dataname} 中不存在")
                    break
            
            if not dataset_found:
                raise ValueError(f"数据集 {dataname} 不存在")
            
            # 这行代码理论上不会执行到，但为了满足类型检查要求
            raise ValueError("未知错误")
                
        except FileNotFoundError:
            raise ValueError(f"配置文件 {config_path} 不存在")
        except yaml.YAMLError as e:
            raise ValueError(f"YAML文件解析错误: {str(e)}")
        except Exception as e:
            raise ValueError(f"移除参与者失败: {str(e)}")
    
  



    def _run_test(self, exp_name, results_dir, gpu_id, work_dir):
        """
        运行模型测试 - 执行test.py文件
        
        Args:
            exp_name: 实验名称
            results_dir: 结果保存目录
            gpu_id: GPU ID
            work_dir: 工作目录（FedHCA2）
            
        Returns:
            dict: 测试结果信息
        """
        try:
            self.logger.info("开始执行模型测试")
            self.send_websocket_message_sync('output', '开始执行模型测试...')
            
            # 构建测试命令
            test_command = [
                'python', 'test.py',
                '--exp', exp_name,
                '--results_dir', results_dir,
                '--evaluate',
                '--save',
                '--gpu_id', '0'  # 始终使用索引0，因为CUDA_VISIBLE_DEVICES已经限定了GPU
            ]
            
            self.logger.info(f"执行测试命令: {' '.join(test_command)}")
            self.send_websocket_message_sync('output', f"执行测试命令: {' '.join(test_command)}")
            
            # 设置环境变量
            env = os.environ.copy()
            env['CUDA_VISIBLE_DEVICES'] = str(gpu_id)
            
            # 执行测试进程
            test_process = subprocess.Popen(
                test_command,
                cwd=work_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=0,
                universal_newlines=True,
                env=env,
                preexec_fn=os.setpgrp if hasattr(os, 'setpgrp') else None
            )
            
            # 保存测试进程引用
            self.test_process = test_process
            
            # 实时捕获测试输出
            if test_process.stdout:
                output_buffer = ""
                while True:
                    # 检查进程是否结束
                    if test_process.poll() is not None:
                        # 读取剩余输出
                        remaining = test_process.stdout.read()
                        if remaining:
                            output_buffer += remaining
                            lines = output_buffer.split('\n')
                            for line in lines:
                                if line.strip():
                                    self.logger.info(line.strip())
                                    self.send_websocket_message_sync('output', line.strip())
                        break
                    
                    # 尝试读取输出
                    try:
                        if sys.platform != 'win32':
                            import select
                            ready, _, _ = select.select([test_process.stdout], [], [], 0.1)
                            if ready:
                                char = test_process.stdout.read(1)
                                if char:
                                    output_buffer += char
                                    if char == '\n':
                                        lines = output_buffer.split('\n')
                                        for line in lines[:-1]:
                                            if line.strip():
                                                self.logger.info(line.strip())
                                                self.send_websocket_message_sync('output', line.strip())
                                        output_buffer = lines[-1] if lines else ""
                        else:
                            char = test_process.stdout.read(1)
                            if char:
                                output_buffer += char
                                if char == '\n':
                                    line = output_buffer.strip()
                                    if line:
                                        self.logger.info(line)
                                        self.send_websocket_message_sync('output', line)
                                    output_buffer = ""
                    except:
                        try:
                            if test_process.stdout:
                                output = test_process.stdout.readline()
                                if output:
                                    self.logger.info(output.strip())
                                    self.send_websocket_message_sync('output', output.strip())
                        except:
                            pass
            
            # 等待测试进程完成（超时1小时）
            try:
                test_return_code = test_process.wait(timeout=3600)
            except subprocess.TimeoutExpired:
                self.logger.warning("测试进程运行超时，强制终止")
                self.kill_test_process()
                test_return_code = -1
            
            # 清除测试进程引用
            self.test_process = None
            
            if test_return_code == 0:
                self.logger.info("模型测试完成")
                self.send_websocket_message_sync('output', '模型测试已完成')
                
                # 尝试读取测试结果文件
                test_results_file = os.path.join(results_dir, exp_name, 'test_results.txt')
                test_results = None
                if os.path.exists(test_results_file):
                    try:
                        with open(test_results_file, 'r') as f:
                            test_results = f.read()
                        self.logger.info(f"测试结果: {test_results}")
                        self.send_websocket_message_sync('output', f"测试结果:\n{test_results}")
                    except Exception as e:
                        self.logger.warning(f"读取测试结果文件失败: {str(e)}")
                
                return {
                    'status': 'completed',
                    'command': ' '.join(test_command),
                    'message': '模型测试已完成',
                    'test_results': test_results
                }
            else:
                error_msg = f"测试失败，返回码: {test_return_code}"
                self.logger.error(error_msg)
                self.send_websocket_message_sync('error', error_msg)
                return {
                    'status': 'failed',
                    'command': ' '.join(test_command),
                    'return_code': test_return_code,
                    'message': error_msg
                }
                
        except Exception as e:
            error_msg = f"执行测试异常: {str(e)}"
            self.logger.error(error_msg)
            self.send_websocket_message_sync('error', error_msg)
            self.test_process = None
            return {
                'status': 'error',
                'message': error_msg
            }
    
    def kill_test_process(self):
        """
        强制终止测试进程
        """
        if self.test_process:
            try:
                if hasattr(os, 'killpg'):
                    os.killpg(os.getpgid(self.test_process.pid), signal.SIGTERM)
                else:
                    self.test_process.terminate()
                self.logger.info("测试进程已终止")
            except Exception as e:
                self.logger.error(f"终止测试进程失败: {str(e)}")
