from flask import Blueprint, request, jsonify, send_file
import logging
import os
import random
from typing import Optional
from services.inference_service import InferenceService

# 配置日志
logger = logging.getLogger(__name__)

def create_inference_blueprint(inference_service: InferenceService):
    inference_bp = Blueprint('inference_bp', __name__)
    
    # -----------------------
    # 文本到任务的匹配
    # -----------------------
    TASK_ALIASES = {
        'semseg': ['semseg', 'seg', 'segmentation', '语义', '语义分割'],
        'normals': ['normals', 'normal', '法线'],
        'edge': ['edge', 'edge detection', '边缘', '边缘检测'],
        'depth': ['depth', '深度', '显示深度']
    }

    def get_task_from_text(text: str) -> Optional[str]:
        """从文本中匹配任务"""
        text = text.lower().strip()
        for task, aliases in TASK_ALIASES.items():
            for alias in aliases:
                if alias in text:
                    return task
        # 如果没有匹配到，则默认返回第一个任务
        return list(TASK_ALIASES.keys())[0]

    @inference_bp.route('/api/inference/run', methods=['POST'])
    def run_inference():
        """
        根据指定的文件名执行模型推理并返回结果图片。
        """
        try:
            data = request.get_json()
            if not data:
                return jsonify({'status': 'error', 'message': '请求体为空或非JSON格式'}), 400

            filename = data.get('filename')
            if not filename:
                return jsonify({'status': 'error', 'message': '请求中缺少 "filename"'}), 400

            # 从请求中获取其他参数
            model_id = data.get('model_id')
            task_text = data.get('task_text', '显示深度')

            logger.info(f"接收到推理请求，文件名: {filename}, 模型ID: {model_id}, 任务: {task_text}")

            # -- 构建图片路径并进行安全检查 --
            image_base_dir = '/mnt/data/ZJX/data/NYUDv2/images/'
            image_path = os.path.abspath(os.path.join(image_base_dir, filename))

            if not image_path.startswith(os.path.abspath(image_base_dir)):
                logger.warning(f"检测到潜在的目录遍历攻击: {filename}")
                return jsonify({'status': 'error', 'message': '无效的文件名'}), 400
            
            if not os.path.isfile(image_path):
                logger.error(f"指定的图片文件未找到: {image_path}")
                return jsonify({'status': 'error', 'message': '指定的图片文件不存在'}), 404
            
            logger.info(f"将使用图片进行推理: {image_path}")
            # -- 结束路径构建 --

            # -- 保留并调整原有逻辑 --
            # 其他参数暂时使用默认值或从请求获取
            output_dir = data.get('output_dir', 'outputs/any_image_result')
            model_path = data.get('model_path', model_id)
            config_path = data.get('config_path', 'configs/nyud_mt.yml')

            result = inference_service.run_inference(
                image_path=image_path, # 使用构建的图片路径
                output_dir=output_dir,
                model_path=model_path,
                config_path=config_path,
                task_text=task_text # 使用请求中的文本
            )

            if result['status'] == 'success':
                task_key = get_task_from_text(task_text)
                if not task_key:
                    return jsonify({'status': 'error', 'message': f'无法从 "{task_text}" 匹配到有效任务'}), 400

                if task_key not in result.get('output_files', {}):
                    return jsonify({'status': 'error', 'message': f'任务 "{task_key}" 的输出文件未找到'}), 404

                # 构建图片的完整路径
                relative_img_path = result['output_files'][task_key]
                # 假设服务返回的路径是相对于 FedHCA2 的
                image_full_path = os.path.join('FedHCA2', relative_img_path)
                
                logger.info(f"正在返回图片: {image_full_path}")

                if not os.path.exists(image_full_path):
                    stdout = result.get("stdout", "")
                    abs_path_line = next((line for line in stdout.split('\n') if f"{task_key}:" in line), None)
                    if abs_path_line:
                        abs_path = abs_path_line.split(':', 1)[1].strip()
                        if os.path.exists(abs_path):
                            logger.info(f"使用在 stdout 中找到的绝对路径: {abs_path}")
                            return send_file(abs_path, mimetype='image/png')

                    logger.error(f"图片文件未找到: {image_full_path}")
                    return jsonify({'status': 'error', 'message': f'图片文件未找到: {image_full_path}'}), 404

                return send_file(image_full_path, mimetype='image/png')
            else:
                return jsonify(result), 500

        except Exception as e:
            logger.error(f"推理接口异常: {str(e)}")
            return jsonify({'status': 'error', 'message': f'推理失败: {str(e)}'}), 500

    @inference_bp.route('/api/inference/random-images', methods=['GET'])
    def get_random_images():
        """
        从指定目录中随机选择7张图片并返回它们的路径。
        """
        try:
            image_dir = '/mnt/data/ZJX/data/NYUDv2/images/'
            if not os.path.isdir(image_dir):
                logger.error(f"图片目录未找到: {image_dir}")
                return jsonify({'status': 'error', 'message': '服务器上未找到图片目录'}), 404

            all_images = [f for f in os.listdir(image_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
            
            if len(all_images) < 7:
                logger.warning(f"目录 {image_dir} 中的图片数量少于7张，将返回所有图片。")
                selected_images = all_images
            else:
                selected_images = random.sample(all_images, 7)

            logger.info(f"成功返回 {len(selected_images)} 张随机图片的文件名。")
            return jsonify({'status': 'success', 'filenames': selected_images})

        except Exception as e:
            logger.error(f"获取随机图片接口异常: {str(e)}")
            return jsonify({'status': 'error', 'message': f'获取随机图片失败: {str(e)}'}), 500

    @inference_bp.route('/api/inference/images/<path:filename>', methods=['GET'])
    def get_image(filename):
        """
        根据文件名从指定目录提供图片。
        支持从 images、depth、edge、segmentation 目录获取图片。
        """
        try:
            # 获取目录类型参数，默认为 images
            dir_type = request.args.get('type', 'images')
            
            # 定义允许的目录类型和对应的路径
            allowed_dirs = {
                'images': '/mnt/data/ZJX/data/NYUDv2/images/',
                # 'depth': '/mnt/data/ZJX/data/NYUDv2/depth/',
                'edge': '/mnt/data/ZJX/data/NYUDv2/edge/',
                'segmentation': '/mnt/data/ZJX/data/NYUDv2/segmentation/'
            }
            
            # 验证目录类型是否合法
            if dir_type not in allowed_dirs:
                logger.warning(f"无效的目录类型: {dir_type}")
                return jsonify({'status': 'error', 'message': f'无效的目录类型，允许的类型: {list(allowed_dirs.keys())}'}), 400
            
            # 获取对应的目录路径
            image_dir = allowed_dirs[dir_type]
            
            # 安全地构建文件路径，防止目录遍历攻击
            safe_path = os.path.abspath(os.path.join(image_dir, filename))
            if not safe_path.startswith(os.path.abspath(image_dir)):
                logger.warning(f"检测到潜在的目录遍历攻击: {filename}")
                return jsonify({'status': 'error', 'message': '无效的文件路径'}), 400

            if not os.path.isfile(safe_path):
                logger.error(f"请求的图片文件未找到: {safe_path}")
                return jsonify({'status': 'error', 'message': '图片未找到'}), 404
                
            logger.info(f"正在发送图片 (类型: {dir_type}): {safe_path}")
            return send_file(safe_path)

        except Exception as e:
            logger.error(f"获取图片接口异常: {str(e)}")
            return jsonify({'status': 'error', 'message': f'获取图片失败: {str(e)}'}), 500

    return inference_bp