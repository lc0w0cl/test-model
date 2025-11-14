"""
Sub-CUT 全局配置文件
用于集中管理项目的各种配置参数
"""

import os

# ==================== 路径配置 ====================


# 模型保存路径
MODEL_SAVE_PATH = '/home/bd/data/LJK/save_model'

# 日志保存路径
# LOG_SAVE_PATH = os.path.join(PROJECT_ROOT,[;] 'logs')

# ==================== 服务配置 ====================

# Flask服务配置
# FLASK_HOST = '0.0.0.0'
# FLASK_PORT = 5002
# FLASK_DEBUG = True



# ==================== 压缩配置 ====================

# 默认使用的GPU ID
DEFAULT_GPU_ID = 1


# 是否开启压缩测试模式
COMPRESSION_TEST_MODE = False

# 是否开启联邦学习测试模式
FEDERATION_TEST_MODE = False


# ==================== 联邦学习配置 ====================

# 联邦学习模型压缩轮次, 0表示使用默认值
COMPRESSION_MAX_ROUNDS = 10
