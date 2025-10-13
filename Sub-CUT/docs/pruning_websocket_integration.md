# 剪枝WebSocket集成使用指南

## 概述

本指南说明如何在CUT/prune_utils.py中集成WebSocket功能，实现剪枝过程的实时进度推送。

## 修改内容

### 1. 函数签名更新

原有的剪枝函数现在支持WebSocket参数：

```python
# 原函数签名
def prune_net(net, criterion, train_loader, num_batches, keep_ratio, device, selected_tasks, tasks):

# 新函数签名
def prune_net(net, criterion, train_loader, num_batches, keep_ratio, device, selected_tasks, tasks, websocket_service=None):
```

### 2. 进度消息推送

在原有的print语句基础上，添加了WebSocket消息推送：

```python
# 原代码
print(f'{i}/{num_batches} calculating gradient')

# 新代码
progress_msg = f'{i}/{num_batches} calculating gradient'
print(progress_msg)

# 使用WebSocket发送进度信息给前端
if websocket_service:
    try:
        websocket_service.send_system_message(
            f"剪枝进度: {progress_msg} ({(i/num_batches)*100:.1f}%)", 
            level='info'
        )
    except Exception as e:
        print(f"WebSocket发送失败: {e}")
```

## 使用方法

### 方法1：通过参数传递WebSocket服务

```python
from services.websocket_service import WebSocketService
from CUT.prune_utils import prune_net

# 初始化WebSocket服务
websocket_service = WebSocketService()

# 调用剪枝函数时传入websocket_service
pruned_model = prune_net(
    net=model,
    criterion=loss_function,
    train_loader=dataloader,
    num_batches=50,
    keep_ratio=0.5,
    device=device,
    selected_tasks=selected_tasks,
    tasks=all_tasks,
    websocket_service=websocket_service  # 新增参数
)
```

### 方法2：使用全局WebSocket服务

```python
from services.websocket_service import WebSocketService
from CUT.prune_utils import prune_net, set_websocket_service

# 初始化并设置全局WebSocket服务
websocket_service = WebSocketService()
set_websocket_service(websocket_service)

# 调用剪枝函数（无需传递websocket_service参数）
pruned_model = prune_net(
    net=model,
    criterion=loss_function,
    train_loader=dataloader,
    num_batches=50,
    keep_ratio=0.5,
    device=device,
    selected_tasks=selected_tasks,
    tasks=all_tasks
)
```

## API接口使用

### 启动剪枝任务

```bash
curl -X POST http://localhost:5000/api/pruning/start \
  -H "Content-Type: application/json" \
  -d '{
    "pruning_type": "standard",
    "num_batches": 20,
    "keep_ratio": 0.6
  }'
```

### 访问演示页面

访问 `http://localhost:5000/api/pruning/demo` 查看实时剪枝进度监控界面。

## 前端WebSocket监听

```javascript
const socket = io();

// 监听系统消息（包括剪枝进度）
socket.on('system_message', function(data) {
    console.log(`[${data.level}] ${data.message}`);
    // 更新UI显示进度
    updateProgressBar(data.message);
});

// 监听连接状态
socket.on('connect', function() {
    console.log('WebSocket连接成功');
});

socket.on('disconnect', function() {
    console.log('WebSocket连接断开');
});
```

## 消息格式

WebSocket发送的系统消息格式：

```json
{
    "type": "system",
    "level": "info",  // info, success, warning, error
    "message": "剪枝进度: 5/10 calculating gradient (50.0%)",
    "timestamp": "2025-01-09T15:30:45.123456"
}
```

## 错误处理

代码中包含了完善的错误处理机制：

1. **WebSocket发送失败**：如果WebSocket发送失败，会打印错误信息但不影响剪枝过程
2. **WebSocket服务未初始化**：如果没有传入websocket_service，剪枝过程正常进行，只是不会发送WebSocket消息
3. **异常捕获**：所有WebSocket操作都包装在try-catch中，确保不会因为WebSocket问题影响主要功能

## 性能考虑

1. **非阻塞**：WebSocket消息发送不会阻塞剪枝计算过程
2. **可选功能**：WebSocket功能是可选的，不影响原有代码的性能
3. **线程安全**：WebSocket服务使用threading模式，确保线程安全

## 扩展功能

可以进一步扩展的功能：

1. **详细进度信息**：发送当前任务、损失值、剪枝比例等详细信息
2. **进度条支持**：发送百分比进度用于前端进度条显示
3. **结果推送**：剪枝完成后推送最终结果和统计信息
4. **错误通知**：剪枝过程中的错误实时推送给前端

## 注意事项

1. 确保Flask应用已正确初始化WebSocket服务
2. 前端页面需要包含Socket.IO客户端库
3. 在生产环境中考虑WebSocket连接的稳定性和重连机制
4. 大量频繁的消息推送可能影响性能，可以考虑批量发送或降低频率