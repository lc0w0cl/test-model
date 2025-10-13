#!/usr/bin/env python3
"""
测试稀疏度信息WebSocket推送功能
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'CUT'))

import torch
import torch.nn as nn
from CUT.prune_utils import print_sparsity, set_websocket_service

class MockWebSocketService:
    """模拟WebSocket服务用于测试"""
    
    def __init__(self):
        self.messages = []
        self.socketio = True  # 模拟socketio存在
    
    def send_system_message(self, message, level='info'):
        """记录发送的消息"""
        self.messages.append({
            'message': message,
            'level': level
        })
        print(f"[WebSocket {level.upper()}] {message}")

class SimpleNet(nn.Module):
    """简单的测试网络"""
    
    def __init__(self):
        super(SimpleNet, self).__init__()
        self.conv1 = nn.Conv2d(3, 16, 3, padding=1)
        self.conv2 = nn.Conv2d(16, 32, 3, padding=1)
        self.fc1 = nn.Linear(32 * 8 * 8, 128)
        self.fc2 = nn.Linear(128, 10)
    
    def forward(self, x):
        x = torch.relu(self.conv1(x))
        x = torch.relu(self.conv2(x))
        x = x.view(x.size(0), -1)
        x = torch.relu(self.fc1(x))
        x = self.fc2(x)
        return x

def test_sparsity_websocket():
    """测试稀疏度WebSocket推送功能"""
    print("=== 稀疏度WebSocket推送测试 ===\n")
    
    # 创建模拟WebSocket服务
    mock_websocket = MockWebSocketService()
    
    # 设置WebSocket服务
    set_websocket_service(mock_websocket)
    
    # 创建测试网络
    net = SimpleNet()
    
    # 人工设置一些权重为0来模拟稀疏性
    with torch.no_grad():
        # 将conv1的一半权重设为0
        net.conv1.weight.data[:8] = 0
        
        # 将fc1的部分权重设为0
        net.fc1.weight.data[:64] = 0
    
    print("1. 测试稀疏度计算和WebSocket推送...")
    
    # 清空消息记录
    mock_websocket.messages = []
    
    # 调用print_sparsity函数
    sparsity_ratio = print_sparsity(net, printing=True)
    
    print(f"\n整体稀疏度: {sparsity_ratio:.4f}")
    
    # 检查WebSocket消息
    print(f"\n2. WebSocket消息记录 (共{len(mock_websocket.messages)}条):")
    for i, msg in enumerate(mock_websocket.messages):
        print(f"   [{i+1}] {msg['level'].upper()}: {msg['message']}")
    
    # 验证消息内容
    layer_messages = [msg for msg in mock_websocket.messages if "Layer" in msg['message']]
    overall_messages = [msg for msg in mock_websocket.messages if "Model Sparsity Now" in msg['message']]
    
    print(f"\n3. 消息分析:")
    print(f"   - 层级稀疏度消息: {len(layer_messages)}条")
    print(f"   - 整体稀疏度消息: {len(overall_messages)}条")
    
    if len(layer_messages) > 0:
        print(f"   - 第一条层级消息: {layer_messages[0]['message']}")
    
    if len(overall_messages) > 0:
        print(f"   - 整体稀疏度消息: {overall_messages[0]['message']}")
    
    # 测试无WebSocket服务的情况
    print(f"\n4. 测试无WebSocket服务的情况...")
    set_websocket_service(None)
    
    print("   调用print_sparsity (应该只有控制台输出，无WebSocket消息):")
    sparsity_ratio_2 = print_sparsity(net, printing=True)
    
    print(f"\n测试完成！稀疏度计算结果一致: {abs(sparsity_ratio - sparsity_ratio_2) < 1e-6}")

if __name__ == "__main__":
    test_sparsity_websocket()