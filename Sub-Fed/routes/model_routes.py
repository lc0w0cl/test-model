from flask import Blueprint, jsonify
import os
import random

# 创建 Blueprint
model_bp = Blueprint('model_bp', __name__)


@model_bp.route('/api/models', methods=['GET'])
def get_model_work():
    """
    查询模型列表接口。
    返回模型对象数组，包含名称、路径、大小和性能指标
    """
    models = []
    model_dir = '/home/bd/data/LJK/save_model/'

    try:
        if os.path.isdir(model_dir):
            for root, dirs, files in os.walk(model_dir):
                for file in files:
                    if file.endswith('.pth'):
                        full_path = os.path.join(root, file)
                        
                        # 构建相对于 model_dir 的相对路径作为模型名称
                        relative_path = os.path.relpath(full_path, model_dir)
                        model_id = relative_path
                        
                        # 获取文件大小
                        size_bytes = os.path.getsize(full_path)
                        size_mb = round(size_bytes / (1024 * 1024), 2)
                        
                        # 生成假数据
                        miou = round(random.uniform(0.65, 0.85), 3)
                        sigma_1_25 = round(random.uniform(0.80, 0.95), 3)
                        
                        models.append({
                            'name': model_id,
                            'path': full_path,
                            'size_mb': size_mb,
                            'miou': miou,
                            'sigma_1_25': sigma_1_25
                        })
        
        return jsonify({
            'status': 'success',
            'message': f'模型列表获取成功，共找到 {len(models)} 个模型',
            'data': models
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'获取模型列表失败: {str(e)}'
        }), 500