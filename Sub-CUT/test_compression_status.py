#!/usr/bin/env python3
"""
测试压缩服务状态管理功能
"""

import requests
import time
import json

def test_compression_status():
    """测试压缩服务状态管理"""
    base_url = "http://localhost:5000"
    
    print("=== 压缩服务状态管理测试 ===\n")
    
    # 1. 查询初始状态
    print("1. 查询初始状态...")
    try:
        response = requests.get(f"{base_url}/api/compression/status")
        if response.status_code == 200:
            data = response.json()
            print(f"   状态: {data['data']['status']}")
            print(f"   消息: {data['data']['message']}")
            print(f"   可以开始新任务: {data['data']['can_start_new_task']}")
        else:
            print(f"   请求失败: {response.status_code}")
    except Exception as e:
        print(f"   连接失败: {e}")
    
    print()
    
    # 2. 启动压缩任务
    print("2. 启动压缩任务...")
    try:
        response = requests.get(f"{base_url}/api/compression/compress")
        if response.status_code == 200:
            data = response.json()
            print(f"   启动结果: {data['message']}")
        else:
            print(f"   启动失败: {response.status_code}")
    except Exception as e:
        print(f"   连接失败: {e}")
    
    print()
    
    # 3. 监控状态变化
    print("3. 监控状态变化...")
    for i in range(10):
        try:
            response = requests.get(f"{base_url}/api/compression/status")
            if response.status_code == 200:
                data = response.json()
                status_info = data['data']
                print(f"   [{i+1}/10] 状态: {status_info['status']} | "
                      f"可开始新任务: {status_info['can_start_new_task']}")
                
                if status_info.get('task_info'):
                    task_info = status_info['task_info']
                    if 'phase' in task_info:
                        print(f"         当前阶段: {task_info['phase']}")
                
                # 如果任务完成或出错，停止监控
                if status_info['status'] in ['completed', 'error']:
                    print(f"   任务结束，最终状态: {status_info['status']}")
                    break
                    
            time.sleep(2)
        except Exception as e:
            print(f"   监控失败: {e}")
            break
    
    print()
    
    # 4. 尝试启动第二个任务（应该被拒绝如果第一个还在运行）
    print("4. 尝试启动第二个压缩任务...")
    try:
        response = requests.get(f"{base_url}/api/compression/compress")
        if response.status_code == 200:
            data = response.json()
            print(f"   结果: {data['message']}")
        else:
            print(f"   请求失败: {response.status_code}")
    except Exception as e:
        print(f"   连接失败: {e}")

if __name__ == "__main__":
    print("请确保Flask服务器正在运行 (python app.py)")
    print("按Enter键开始测试...")
    input()
    
    test_compression_status()