import logging
import os
import sys
import io
from contextlib import redirect_stdout
# 动态添加 FedHCA2 目录到 sys.path
fedhca2_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'FedHCA2'))
if fedhca2_path not in sys.path:
    sys.path.insert(0, fedhca2_path)


# 假设此服务从 Sub-Fed 目录启动，因此 FedHCA2 是一个可导入的包
from FedHCA2.infer_multitask_image import main as infer_main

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
        # 在这里可以加载模型或其他初始化操作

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
        original_argv = sys.argv
        try:
            # 将相对于 FedHCA2 的路径转换为绝对路径
            abs_config_path = os.path.join(fedhca2_path, config_path)
            abs_model_path = os.path.join(fedhca2_path, model_path)
            abs_output_dir = os.path.join(fedhca2_path, output_dir)

            if not os.path.exists(image_path):
                raise FileNotFoundError(f"输入图片不存在: {image_path}")
            
            if not os.path.exists(abs_config_path):
                raise FileNotFoundError(f"配置文件不存在: {abs_config_path}")

            os.makedirs(abs_output_dir, exist_ok=True)

            # 通过直接调用 main 函数来执行推理
            # The script name 'infer_multitask_image.py' is a placeholder for argparse
            sys.argv = [
                'infer_multitask_image.py',
                '--config', abs_config_path,
                '--checkpoint', abs_model_path,
                '--image', image_path,
                '--output_dir', abs_output_dir,
                '--task_text', task_text
            ]

            logger.info(f"直接调用推理函数: {' '.join(sys.argv)}")

            stdout_capture = io.StringIO()
            with redirect_stdout(stdout_capture):
                try:
                    infer_main()
                except SystemExit as e:
                    # Argparse calls sys.exit on error, which raises SystemExit
                    if e.code != 0:
                        raise RuntimeError(f"推理脚本参数错误或执行期间退出，退出代码: {e.code}")

            stdout = stdout_capture.getvalue()
            logger.info(f"推理成功完成:\n{stdout}")

            # 假设输出文件名与输入文件名相关
            base_name = os.path.splitext(os.path.basename(image_path))[0]
            output_files = {
                "depth": os.path.join(output_dir, f"{base_name}_depth.png"),
                "edge": os.path.join(output_dir, f"{base_name}_edge.png"),
                "normals": os.path.join(output_dir, f"{base_name}_normals.png"),
                "semseg": os.path.join(output_dir, f"{base_name}_semseg.png"),
            }

            return {
                "status": "success",
                "message": "推理成功",
                "output_files": output_files,
                "stdout": stdout
            }

        except FileNotFoundError as e:
            logger.error(f"文件未找到: {str(e)}")
            return {"status": "error", "message": str(e)}
        except Exception as e:
            logger.error(f"执行推理时发生未知错误: {str(e)}")
            return {"status": "error", "message": f"未知错误: {str(e)}"}
        finally:
            # 确保恢复 sys.argv
            sys.argv = original_argv
