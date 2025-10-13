# Flask机器学习服务器

这是一个基于Flask的机器学习服务器，提供了完整的模型管理、推理、性能评估、压缩、本地学习和联邦学习功能。

## 项目结构

```
LJK/
├── app.py                              # 主Flask应用
├── requirements.txt                    # 项目依赖
├── services/                          # 服务层
│   ├── __init__.py                    # 包初始化
│   ├── model_service.py               # 模型管理服务
│   ├── inference_service.py           # 推理服务
│   ├── performance_service.py         # 性能评估服务
│   ├── compression_service.py         # 模型压缩服务
│   ├── local_learning_service.py      # 本地学习服务
│   └── federated_learning_service.py  # 联邦学习服务
└── README.md                          # 项目说明
```

## 功能特性

### 1. 模型管理
- 获取模型列表
- 模型信息查询
- 模型状态管理

### 2. 模型推理
- 单次推理
- 批量推理
- 推理历史记录

### 3. 性能评估
- 多指标评估
- 模型对比
- 基准测试

### 4. 模型压缩
- 量化压缩
- 剪枝压缩
- 知识蒸馏
- 低秩近似
- 哈夫曼编码

### 5. 本地学习
- 模型训练
- 超参数调优
- 训练状态监控
- 模型导出

### 6. 联邦学习
- 联邦训练启动
- 参与者管理
- 训练状态监控
- 联邦模型导出

## API接口文档

### 基础接口

#### 获取服务状态
```
GET /api/status
```

### 模型管理接口

#### 获取模型列表
```
GET /api/models
```

**响应示例：**
```json
{
  "status": "success",
  "data": [
    {
      "id": "model_001",
      "name": "ResNet50",
      "type": "CNN",
      "framework": "PyTorch",
      "status": "active",
      "created_at": "2024-01-01",
      "description": "用于图像分类的ResNet50模型"
    }
  ],
  "message": "模型列表获取成功"
}
```

### 推理接口

#### 模型推理
```
POST /api/inference
```

**请求参数：**
```json
{
  "model_id": "model_001",
  "input_data": [1, 2, 3, 4]
}
```

**响应示例：**
```json
{
  "status": "success",
  "data": {
    "inference_id": "inf_1234567890_1234",
    "model_id": "model_001",
    "output": {
      "predictions": [
        {"class": "cat", "confidence": 0.85},
        {"class": "dog", "confidence": 0.12}
      ]
    },
    "inference_time": 0.123
  },
  "message": "推理完成"
}
```

### 性能评估接口

#### 评估模型性能
```
POST /api/performance/evaluate
```

**请求参数：**
```json
{
  "model_id": "model_001",
  "test_data": [...],
  "metrics": ["accuracy", "precision", "recall"]
}
```

### 模型压缩接口

#### 压缩模型
```
POST /api/compression/compress
```

**请求参数：**
```json
{
  "model_id": "model_001",
  "compression_type": "quantization",
  "compression_params": {
    "bits": 8,
    "method": "dynamic"
  }
}
```

### 本地学习接口

#### 训练模型
```
POST /api/local-learning/train
```

**请求参数：**
```json
{
  "model_config": {
    "type": "CNN",
    "layers": [...]
  },
  "training_data": [...],
  "training_params": {
    "epochs": 10,
    "batch_size": 32,
    "learning_rate": 0.001
  }
}
```

### 联邦学习接口

#### 启动联邦学习
```
POST /api/federated-learning/start
```

**请求参数：**
```json
{
  "federation_config": {
    "rounds": 10,
    "aggregation_method": "fedavg"
  },
  "participants": [
    {
      "id": "participant_1",
      "name": "Client 1",
      "data_size": 5000
    }
  ]
}
```

#### 获取联邦学习状态
```
GET /api/federated-learning/status/<federation_id>
```

## 安装和运行

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 启动服务器
```bash
python app.py
```

### 3. 访问服务
- 本地访问：http://127.0.0.1:5000
- 网络访问：http://192.168.50.24:5000

## 开发说明

### 服务层架构
每个服务类都遵循相同的设计模式：
- 初始化方法设置默认状态
- 主要功能方法提供核心业务逻辑
- 辅助方法处理数据转换和验证
- 历史记录方法提供操作追踪

### 扩展指南
1. 添加新的服务类到`services/`目录
2. 在`app.py`中导入并初始化服务
3. 添加对应的API路由
4. 更新README文档

### 注意事项
- 当前实现为演示版本，使用模拟数据
- 生产环境需要集成真实的机器学习框架
- 建议添加身份验证和权限控制
- 需要添加数据库持久化存储

## 技术栈
- **后端框架**: Flask 2.3.3
- **Python版本**: 3.8+
- **依赖管理**: pip + requirements.txt

## 许可证
MIT License