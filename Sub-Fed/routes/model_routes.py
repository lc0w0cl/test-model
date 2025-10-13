from flask import Blueprint, jsonify
import os

# 创建 Blueprint
model_bp = Blueprint('model_bp', __name__)

@model_bp.route('/api/models', methods=['GET'])
def get_model_work():
    """
    查询模型工作状态的接口。
    """
    models = ["/home/bd/data/LJK/Sub-Fed/FedHCA2/results/nyud_mt/checkpoints/checkpoint.pth"]
    model_dir = '/home/bd/data/LJK/Sub-CUT/save_model/cityscapes'

    try:
        if os.path.isdir(model_dir):
            compressed_models = os.listdir(model_dir)
            models.extend(compressed_models)
        
        return jsonify({
            'status': 'success',
            'message': '模型列表获取成功',
            'data': [os.path.join(model_dir, model) for model in models]
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'获取模型列表失败: {str(e)}'
        }), 500