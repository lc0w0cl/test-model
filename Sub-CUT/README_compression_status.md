# 模型压缩状态管理功能说明

## 功能概述

本功能为模型压缩服务添加了完整的状态管理和实时监控能力，包括：

1. **状态管理**：跟踪压缩任务的执行状态
2. **WebSocket实时推送**：实时推送进度信息和稀疏度统计
3. **前端可视化**：提供直观的状态监控界面
4. **并发控制**：防止重复启动压缩任务

## 主要组件

### 1. 后端状态管理 (`compression_service.py`)

- **状态变量**：`_status` 跟踪任务状态
  - `idle`: 空闲中（默认状态）
  - `running`: 运行中
  - `completed`: 已完成
  - `error`: 出错

- **API接口**：
  - `GET /api/compression/status`: 查询当前状态
  - `GET /api/compression/compress`: 启动压缩任务

### 2. 稀疏度信息推送 (`prune_utils.py`)

修改了 `print_sparsity` 函数，现在会通过WebSocket实时推送：
- 每层的稀疏度信息
- 整体模型稀疏度统计

### 3. 前端监控界面 (`compression_status.html`)

- **状态卡片**：显示当前任务状态和详细信息
- **稀疏度面板**：实时显示模型稀疏度统计
- **消息日志**：记录所有操作和进度信息
- **自动刷新**：每2秒自动更新状态

## 使用方法

### 1. 启动服务

```bash
cd Sub-CUT
python app.py
```

### 2. 访问监控界面

打开浏览器访问：`http://localhost:5000/compression-status`

### 3. 查询状态

通过API查询当前状态：
```bash
curl http://localhost:5000/api/compression/status
```

返回示例：
```json
{
  "status": "success",
  "data": {
    "status": "idle",
    "message": "空闲中，可以开始新的压缩任务",
    "can_start_new_task": true,
    "task_info": null
  }
}
```

### 4. 启动压缩任务

```bash
curl http://localhost:5000/api/compression/compress
```

## 功能特性

### 状态管理
- ✅ 系统重启后自动重置为空闲状态
- ✅ 线程安全的状态更新
- ✅ 防止重复启动任务
- ✅ 详细的任务信息记录

### 实时监控
- ✅ WebSocket实时消息推送
- ✅ 稀疏度信息可视化
- ✅ 进度百分比显示
- ✅ 错误信息及时反馈

### 用户界面
- ✅ 响应式设计
- ✅ 状态指示器
- ✅ 自动刷新功能
- ✅ 消息分类显示

## 测试工具

### 1. 状态管理测试
```bash
cd Sub-CUT
python test_compression_status.py
```

### 2. 稀疏度推送测试
```bash
cd Sub-CUT
python test_sparsity_websocket.py
```

## 技术实现

### 状态同步机制
- 使用线程锁确保状态更新的原子性
- WebSocket消息触发状态刷新
- 定时器自动更新状态显示

### 稀疏度数据处理
- 正则表达式解析稀疏度消息
- 实时更新统计面板
- 层级和整体稀疏度分别显示

### 错误处理
- WebSocket连接异常处理
- API请求失败重试机制
- 用户友好的错误提示

## 扩展功能

可以进一步扩展的功能：
- 历史任务记录
- 性能指标统计
- 邮件/短信通知
- 多任务队列管理
- 任务优先级设置

## 注意事项

1. 确保WebSocket服务正常运行
2. 压缩任务可能耗时较长，请耐心等待
3. 建议在稳定的网络环境下使用
4. 如遇到问题，请查看控制台日志