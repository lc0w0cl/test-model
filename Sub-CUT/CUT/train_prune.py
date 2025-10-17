from argparse import ArgumentParser


import os
import torch
from torch.utils.data import DataLoader
import torch.nn as nn
from .dataloaders import *
from .scene_net import *
from .loss import SceneNetLoss
from .train import train

from .evaluation import SceneNetEval

import argparse

# if __name__ == "__main__":
def main(dataset="cityscapes", ratio=90, method="prune_pt", dest='save_model', batch_update=16, websocket_service=None):
    dest  = os.path.join(dest, dataset)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    network_name = f"{dataset}_{method}_{ratio}"

    os.makedirs(dest, exist_ok=True)
    os.makedirs(f"logs/{dataset}", exist_ok=True)
    log_file = open(f"logs/{dataset}/{network_name}.txt", "w")

    if dataset == "nyuv2_3":
        from .config_nyuv2_3task import Config
        config = Config()
        train_dataset = NYU_v2(config.DATA_ROOT, 'train', crop_h=config.CROP_H, crop_w=config.CROP_W)
        train_loader = DataLoader(train_dataset, batch_size = config.BATCH_SIZE, num_workers = 8, shuffle=True, pin_memory=True)
        test_dataset = NYU_v2(config.DATA_ROOT, 'test')
        test_loader = DataLoader(test_dataset, batch_size = 1, num_workers = 8, shuffle=True, pin_memory=True)
    elif dataset == "cityscapes":
        from .config_cityscapes import Config
        config = Config()
        train_dataset = CityScapes(config.DATA_ROOT, 'train', crop_h=config.CROP_H, crop_w=config.CROP_W)
        train_loader = DataLoader(train_dataset, batch_size = config.BATCH_SIZE, num_workers = 8, shuffle=True, pin_memory=True)
        test_dataset = CityScapes(config.DATA_ROOT, 'test')
        test_loader = DataLoader(test_dataset, batch_size = 1, num_workers = 8, shuffle=True, pin_memory=True)
    elif dataset == "taskonomy":
        from .config_taskonomy import Config
        config = Config()
        train_dataset = Taskonomy(config.DATA_ROOT, 'train', crop_h=config.CROP_H, crop_w=config.CROP_W)
        train_loader = DataLoader(train_dataset, batch_size = config.BATCH_SIZE, num_workers = 8, shuffle=True, pin_memory=True)
        test_dataset = Taskonomy(config.DATA_ROOT, 'test')
        test_loader = DataLoader(test_dataset, batch_size = config.BATCH_SIZE, num_workers = 8, shuffle=True, pin_memory=True)
    else:
        print("Unrecognized Dataset Name.")
        exit()

    print("TrainDataset:", len(train_dataset))
    print("TestDataset:", len(test_dataset))

    ####################################
    # It is mainly realized by freezing the parameters of unselected tasks and eliminating the loss function of unselected tasks.
    # The elimination of unselected task loss function is mainly realized by adding the number '0 to 4' in the criterion_task parameter.
    # 0 to 4 correspond to task 1 to task 5, respectively.
    ##########################
    criterion_task = config.TASKS
    if not isinstance(criterion_task, list):
        criterion_task = [criterion_task]
    # print(criterion_task)

    net = SceneNet(config.TASKS_NUM_CLASS, config.BACKBONE_NAME).to(device)

    import torch.nn.utils.prune as prune
    # import torch.nn.functional as F
    from .prune_utils import print_sparsity
    for module in net.modules():
        # Check if it's basic block
        if isinstance(module, nn.modules.conv.Conv2d) or isinstance(module, nn.modules.Linear):
            module = prune.identity(module, 'weight')

    saved_path = f"save_model/{ratio}_{dataset}/{dataset}_{method}_{ratio}.pth"
    
    saved_state_dict = torch.load(saved_path)
    # new_state_dict = {}
    # for key, value in saved_state_dict.items():
    #     new_key = 'module.' + key
    #     new_state_dict[new_key] = value
    net.load_state_dict(saved_state_dict)

    for module in net.modules():
        # Check if it's basic block
        if isinstance(module, nn.modules.conv.Conv2d) or isinstance(module, nn.modules.Linear):
            module.weight = module.weight_orig * module.weight_mask
    print_sparsity(net)

    criterion = SceneNetLoss(dataset, criterion_task, config.TASKS_NUM_CLASS, config.LAMBDAS, device, config.DATA_ROOT)
    optimizer = torch.optim.Adam(net.parameters(), lr = config.RETRAIN_LR, weight_decay = config.WEIGHT_DECAY)

    scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=config.RETRAIN_DECAY_LR_FREQ, gamma=config.DECAY_LR_RATE)

    net = train(net, dataset, criterion, optimizer, scheduler, train_loader, test_loader, network_name, batch_update, max_iters = config.RETRAIN_EPOCH, save_model=True, log_file=log_file, method=method, dest=dest, websocket_service=websocket_service)
    print_sparsity(net)
    # torch.save(net.state_dict(), f"{dest}/final_{network_name}.pth")

    evaluator = SceneNetEval(device, config.TASKS, config.TASKS_NUM_CLASS, config.IMAGE_SHAPE, dataset, config.DATA_ROOT)
    print(f"{dest}/best_{network_name}.pth")
    net.load_state_dict(torch.load(f"{dest}/best_{network_name}.pth"))
    net.eval()
    res = evaluator.get_final_metrics(net, test_loader)

    log_file.write(str(res))
    print(res)
    log_file.close()
    
    # 返回可JSON序列化的模型信息、存储路径和性能参数
    model_info = {
        'network_name': network_name,
        'dataset': dataset,
        'method': method,
        'sparsity_ratio': ratio,
        'model_path': f"{dest}/best_{network_name}.pth",
        'final_model_path': f"{dest}/final_{network_name}.pth",
        'log_path': f"logs/{dataset}/{network_name}.txt",
        'performance_metrics': res,
        'device': str(device),
        'batch_update': batch_update,
        'tasks': config.TASKS if hasattr(config, 'TASKS') else None,
        'backbone_name': config.BACKBONE_NAME if hasattr(config, 'BACKBONE_NAME') else None,
        'retrain_epochs': config.RETRAIN_EPOCH if hasattr(config, 'RETRAIN_EPOCH') else None,
        'retrain_lr': config.RETRAIN_LR if hasattr(config, 'RETRAIN_LR') else None
    }
    
    # 中文指标名称映射
    metric_name_map = {
        "mIoU": "平均交并比",
        "Pixel Acc": "像素准确率",
        "err": "错误率",
        "abs_err": "绝对误差",
        "rel_err": "相对误差",
        "sigma_1.25": "准确率 (阈值1.25)"
    }
    
    # 通过WebSocket发送训练完成的最终结果到前端
    if websocket_service:
        try:
            # 发送训练完成通知
            websocket_service.send_system_message(
                f"🎉 模型训练完成！网络: {network_name}",
                level='success'
            )
            
            # 发送详细的性能指标
            if res:
                metrics_msg = f"📊 性能指标 - 数据集: {dataset}, 方法: {method}, 稀疏度: {ratio}%"
                websocket_service.send_system_message(metrics_msg, level='info')
                
                # 发送具体的性能数据
                for task, metrics in res.items():
                    if isinstance(metrics, dict):
                        for metric_name, value in metrics.items():
                            if isinstance(value, (int, float)):
                                chinese_name = metric_name_map.get(metric_name, "")
                                if chinese_name:
                                    metric_msg = f"  {task} - {metric_name} ({chinese_name}): {value:.4f}"
                                else:
                                    metric_msg = f"  {task} - {metric_name}: {value:.4f}"
                                websocket_service.send_system_message(metric_msg, level='info')
            
            # 发送模型保存路径信息
            websocket_service.send_system_message(
                f"💾 模型已保存至: {model_info['model_path']}",
                level='info'
            )
            
            # 发送完整的结果数据（用于前端进一步处理）
            websocket_service.send_notification(
                "训练完成",
                f"模型 {network_name} 训练完成，性能指标已更新"
            )
            
        except Exception as e:
            print(f"WebSocket发送结果时出错: {str(e)}")
    
    return model_info