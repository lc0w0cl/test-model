from flask import Blueprint, jsonify, request
import os
import ast

# 创建 Blueprint
model_bp = Blueprint('model_bp', __name__)


def read_performance_metrics(model_dir_path):
    """
    读取模型目录下的 test_results.txt 文件，获取性能指标
    如果同级目录不存在，则向上一级目录查找
    
    Args:
        model_dir_path: 模型所在目录路径
    
    Returns:
        str: 性能指标内容，如果文件不存在则返回空字符串
    """
    # 先在同级目录查找
    test_results_path = os.path.join(model_dir_path, 'test_results.txt')
    
    if not os.path.exists(test_results_path):
        # 同级目录不存在，尝试在上一级目录查找
        parent_dir = os.path.dirname(model_dir_path)
        test_results_path = os.path.join(parent_dir, 'test_results.txt')
        
        if not os.path.exists(test_results_path):
            return ''
    
    try:
        with open(test_results_path, 'r', encoding='utf-8') as f:
            return f.read().strip()
    except Exception as e:
        print(f"读取性能指标文件失败: {test_results_path}, 错误: {str(e)}")
        return ''


@model_bp.route('/api/models', methods=['GET'])
def get_model_work():
    """
    查询模型列表接口。
    返回模型对象数组，包含名称、路径、大小和性能指标
    支持 source 参数来指定数据来源
    """
    # 获取来源参数
    source = request.args.get('source', 'default')
    
    models = []
    
    try:
        # 如果来源是 single_compress，直接返回指定模型
        if source == 'single_compress':
            single_compress_model_path = '/home/bd/data/ZJX/MP/DiSparse-Multitask-Model-Compression/save_model/release_test/taskonomy_base/best_taskonomy_base.pth'
            
            if os.path.exists(single_compress_model_path):
                # 获取文件大小
                size_bytes = os.path.getsize(single_compress_model_path)
                size_mb = round(size_bytes / (1024 * 1024), 2)
                
                # 获取模型所在目录
                model_dir = os.path.dirname(single_compress_model_path)
                metrics = read_performance_metrics(model_dir)
                
                model_data = {
                    'name': 'best_taskonomy_base.pth',
                    'path': single_compress_model_path,
                    'size_mb': size_mb,
                    'metrics': metrics
                }
                
                models.append(model_data)
            else:
                return jsonify({
                    'status': 'error',
                    'message': f'single_compress 模型文件不存在: {single_compress_model_path}'
                }), 404
        else:
            # 默认行为：扫描 save_model 目录
            model_dir = '/home/bd/data/LJK/save_model/'
            
            if os.path.isdir(model_dir):
                for root, dirs, files in os.walk(model_dir):
                    for file in files:
                        if file.endswith('.pth'):
                            full_path = os.path.join(root, file)
                            
                            # 构建模型 ID
                            if file == 'checkpoint.pth':
                                # 如果文件名是 checkpoint.pth，使用相对于 model_dir 的完整相对路径作为模型 ID
                                model_id = os.path.relpath(full_path, model_dir)
                            else:
                                # 否则，只使用文件名作为模型 ID
                                model_id = file
                            
                            # 获取文件大小
                            size_bytes = os.path.getsize(full_path)
                            size_mb = round(size_bytes / (1024 * 1024), 2)
                            
                            # 读取性能指标
                            metrics = read_performance_metrics(root)
                            
                            model_data = {
                                'name': model_id,
                                'path': full_path,
                                'size_mb': size_mb,
                                'metrics': metrics
                            }
                            
                            models.append(model_data)

            # 默认情况下也返回 best_taskonomy_base.pth 模型
            single_compress_model_path = '/home/bd/data/ZJX/MP/DiSparse-Multitask-Model-Compression/save_model/release_test/taskonomy_base/best_taskonomy_base.pth'
            if os.path.exists(single_compress_model_path):
                # 获取文件大小
                size_bytes = os.path.getsize(single_compress_model_path)
                size_mb = round(size_bytes / (1024 * 1024), 2)
                
                # 获取模型所在目录
                model_dir = os.path.dirname(single_compress_model_path)
                metrics = read_performance_metrics(model_dir)
                
                model_data = {
                    'name': 'best_taskonomy_base.pth',
                    'path': single_compress_model_path,
                    'size_mb': size_mb,
                    'metrics': metrics
                }
                
                models.append(model_data)
        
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