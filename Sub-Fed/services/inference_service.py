import logging
import os
import sys
import io
from contextlib import redirect_stdout
import json
import asyncio
import threading
import subprocess
from typing import Optional, Callable
from datetime import datetime

# 动态添加 FedHCA2 目录到 sys.path
fedhca2_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'FedHCA2'))
if fedhca2_path not in sys.path:
    sys.path.insert(0, fedhca2_path)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class InferenceService:
    """
    提供模型推理相关服务的类
    """
    def __init__(self):
        """
        初始化InferenceService
        """
        logger.info("InferenceService initialized.")
        self.websocket_callback: Optional[Callable] = None

    def set_websocket_callback(self, callback: Callable):
        """设置WebSocket回调函数用于发送实时输出"""
        self.websocket_callback = callback

    def send_websocket_message_sync(self, message_type: str, content: str):
        """同步方式发送WebSocket消息 - 简化格式"""
        if self.websocket_callback:
            message = {
                'type': message_type,
                'content': content,
                'timestamp': datetime.now().isoformat()
            }
            try:
                def run_callback():
                    try:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        loop.run_until_complete(self.websocket_callback(json.dumps(message)))
                        loop.close()
                    except Exception as e:
                        logger.error(f"WebSocket发送失败: {str(e)}")
                
                thread = threading.Thread(target=run_callback, daemon=True)
                thread.start()
                    
            except Exception as e:
                logger.error(f"WebSocket发送失败: {str(e)}")


    def run_inference(self, image_path: str, output_dir: str, model_path: str, config_path: str, task_text: str) -> dict:
        """
        执行多任务推理
        :param image_path: 输入图片路径
        :param output_dir: 推理结果输出目录
        :param model_path: 模型权重路径
        :param config_path: 配置文件路径
        :param task_text: 任务描述文本
        :return: 包含推理结果或错误信息的字典
        """
        try:
            abs_config_path = os.path.join(fedhca2_path, config_path)
            abs_model_path = os.path.join(fedhca2_path, model_path)
            abs_output_dir = os.path.join(fedhca2_path, output_dir)

            if not os.path.exists(image_path):
                raise FileNotFoundError(f"输入图片不存在: {image_path}")
            
            if not os.path.exists(abs_config_path):
                raise FileNotFoundError(f"配置文件不存在: {abs_config_path}")

            os.makedirs(abs_output_dir, exist_ok=True)

            command = [
                sys.executable,
                'infer_multitask_image.py',
                '--config', abs_config_path,
                '--checkpoint', abs_model_path,
                '--image', image_path,
                '--output_dir', abs_output_dir,
                '--task_text', task_text
            ]
            
            logger.info(f"执行推理命令: {' '.join(command)}")
            self.send_websocket_message_sync('info', f"执行推理命令: {' '.join(command)}")

            process = subprocess.Popen(
                command,
                cwd=fedhca2_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )

            full_output = []
            if process.stdout:
                for line in iter(process.stdout.readline, ''):
                    logger.info(line.strip())
                    self.send_websocket_message_sync('output', line.strip())
                    full_output.append(line)
            
            return_code = process.wait()
            
            if return_code != 0:
                error_message = f"推理失败，返回码: {return_code}"
                logger.error(error_message)
                self.send_websocket_message_sync('error', error_message)
                return {"status": "error", "message": error_message, "stdout": "".join(full_output)}


            # 假设输出文件名与输入文件名相关
            base_name = os.path.splitext(os.path.basename(image_path))
            output_files = {
                "depth": os.path.join(output_dir, f"{base_name}_depth.png"),
                "edge": os.path.join(output_dir, f"{base_name}_edge.png"),
                "normals": os.path.join(output_dir, f"{base_name}_normals.png"),
                "semseg": os.path.join(output_dir, f"{base_name}_semseg.png"),
            }
            
            # success_message = "推理成功完成"
            # logger.info(success_message)
            # self.send_websocket_message_sync('success', success_message)

            return {
                "status": "success",
                "message": "推理成功",
                "output_files": output_files,
                "stdout": "".join(full_output)
            }

        except FileNotFoundError as e:
            logger.error(f"文件未找到: {str(e)}")
            self.send_websocket_message_sync('error', f"文件未找到: {str(e)}")
            return {"status": "error", "message": str(e)}
        except Exception as e:
            logger.error(f"执行推理时发生未知错误: {str(e)}")
            self.send_websocket_message_sync('error', f"未知错误: {str(e)}")
            return {"status": "error", "message": f"未知错误: {str(e)}"}
