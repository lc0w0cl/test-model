from flask import Blueprint, jsonify
import os

# 创建 Blueprint
model_bp = Blueprint('model_bp', __name__)

@model_bp.route('/api/models', methods=['GET'])
def get_model_work():
    """
    查询模型工作状态的接口。
    递归扫描 save_model 目录下所有 .pth 文件
    """
    models = ["/home/bd/data/LJK/Sub-Fed/FedHCA2/results/nyud_mt/checkpoints/checkpoint.pth"]
    model_dir = '/home/bd/data/LJK/save_model/'

    try:
        # 递归扫描所有子目录中的 .pth 文件
        if os.path.isdir(model_dir):
            for root, dirs, files in os.walk(model_dir):
                for file in files:
                    if file.endswith('.pth'):
                        # 构建完整路径
                        full_path = os.path.join(root, file)
                        models.append(full_path)
        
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