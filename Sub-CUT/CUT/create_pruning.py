import os
import torch
from torch.utils.data import DataLoader

from dataloaders import *
from scene_net import *
from prune_utils import *
from loss import Our_SceneNetLoss

import argparse

def create_pruned_model_nyuv2(net, ratio, criterion, train_loader, num_batches, device, selected_tasks, tasks):
    if ratio == 90:
        keep_ratio = 0.08
    elif ratio == 70:
        keep_ratio = 0.257
    elif ratio == 50:
        keep_ratio = 0.46
    elif ratio == 30:
        keep_ratio = 0.675
    else:
        keep_ratio = (100 - ratio) / 100
    net = prune_net(net, criterion, train_loader, num_batches, keep_ratio, device, selected_tasks, tasks)
    return net

def create_pruned_model_cityscapes(net, ratio, criterion, train_loader, num_batches, device, selected_tasks, tasks):
    if ratio == 90:
        keep_ratio = 0.095
    elif ratio == 70:
        keep_ratio = 0.3
    elif ratio == 50:
        keep_ratio = 0.51
    elif ratio == 30:
        keep_ratio = 0.71
    else:
        keep_ratio = (100 - ratio) / 100
    net = prune_net(net, criterion, train_loader, num_batches, keep_ratio, device, selected_tasks, tasks)
    return net

def create_pruned_model_taskonomy(net, ratio, criterion, train_loader, num_batches, device, selected_tasks, tasks):
    if ratio == 90:
        keep_ratio = 0.1
    elif ratio == 70:
        keep_ratio = 0.257
    elif ratio == 50:
        keep_ratio = 0.5
    elif ratio == 30:
        keep_ratio = 0.675
    else:
        keep_ratio = (100 - ratio) / 100
    net = prune_net(net, criterion, train_loader, num_batches, keep_ratio, device, selected_tasks, tasks)
    return net

def create_prune_model(dataset, ratio, num_batches, method, config, device, net, train_loader, selected_tasks):
    if method == "prune_pt":
        criterion = Our_SceneNetLoss(dataset, config.TASKS, config.TASKS_NUM_CLASS, config.LAMBDAS, device, config.DATA_ROOT)
        if dataset in ["nyuv2", 'nyuv2_3']:
            net = create_pruned_model_nyuv2(net, ratio, criterion, train_loader, num_batches, device, selected_tasks, tasks=config.TASKS)
        elif dataset == "cityscapes":
            net = create_pruned_model_cityscapes(net, ratio, criterion, train_loader, num_batches, device, selected_tasks, tasks=config.TASKS)
        elif dataset == "taskonomy":
            net = create_pruned_model_taskonomy(net, ratio, criterion, train_loader, num_batches, device, selected_tasks, tasks=config.TASKS)
    else:
        print("Unrecognized Dataset Name.")
        
    return net

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', type=str, help='dataset: choose between nyuv2_3, cityscapes, taskonomy', default="cityscapes")
    parser.add_argument('--num_batches',type=int, help='number of batches to estimate importance', default=50)
    parser.add_argument('--method', type=str, help='method name', default="prune_pt")
    parser.add_argument('--ratio',type=int, help='percentage of sparsity level', default=90)
    parser.add_argument('--dest', default='save_model', type=str, help='Destination Save Folder.')
    parser.add_argument('--net_name', default='ResNet34', type=str, help='net_name: choose between ResNet18, ResNet34, ResNet50, ResNet101, ResNet152')
    args = parser.parse_args()

    dataset = args.dataset
    ratio = args.ratio
    num_batches = args.num_batches
    method = args.method
    dest = args.dest
    backbone_name = args.net_name
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    
    if dataset == "nyuv2_3":
        from config_nyuv2_3task import Config
        config = Config()
        train_dataset = NYU_v2(config.DATA_ROOT, 'train', crop_h=config.CROP_H, crop_w=config.CROP_W)
        train_loader = DataLoader(train_dataset, batch_size = config.BATCH_SIZE, num_workers = 8, shuffle=True, pin_memory=True)
        # test_dataset = NYU_v2(config.DATA_ROOT, 'test')
        # test_loader = DataLoader(test_dataset, batch_size = 1, num_workers = 8, shuffle=True, pin_memory=True)
    elif dataset == "cityscapes":
        from config_cityscapes import Config
        config = Config()
        train_dataset = CityScapes(config.DATA_ROOT, 'train', crop_h=config.CROP_H, crop_w=config.CROP_W)
        train_loader = DataLoader(train_dataset, batch_size = int(config.BATCH_SIZE / 2), num_workers = 8, shuffle=True, pin_memory=True)
        # test_dataset = CityScapes(config.DATA_ROOT, 'test')
        # test_loader = DataLoader(test_dataset, batch_size = 1, num_workers = 8, shuffle=True, pin_memory=True)
    elif dataset == "taskonomy":
        from config_taskonomy import Config
        config = Config()
        train_dataset = Taskonomy(config.DATA_ROOT, 'train', crop_h=config.CROP_H, crop_w=config.CROP_W)
        train_loader = DataLoader(train_dataset, batch_size = config.BATCH_SIZE//4, num_workers = 8, shuffle=True, pin_memory=True)
        # test_dataset = Taskonomy(config.DATA_ROOT, 'test')
        # test_loader = DataLoader(test_dataset, batch_size = 1, num_workers = 8, shuffle=True, pin_memory=True)
    else:
        print("Unrecognized Dataset Name.")
        exit()

    # selected_tasks=[config.TASKS[3], config.TASKS[4]] # Tasks to be selected
    selected_tasks = config.TASKS
    if not isinstance(selected_tasks, list):
        selected_tasks = [selected_tasks]

    network_name = f"{dataset}_{method}_{ratio}"
    save_path = f"{dest}/{ratio}_{dataset}/{network_name}.pth"
    os.makedirs(f"{dest}/{ratio}_{dataset}", exist_ok=True)
    print(save_path)

    net = SceneNet(config.TASKS_NUM_CLASS, backbone_name).to(device)
    if dataset == "taskonomy":
        trained_model_path = "/home/bd/data/ZJX/MP/DiSparse-Multitask-Model-Compression/save_model/release_test/taskonomy_base/best_taskonomy_base.pth"
    elif dataset == "nyuv2_3":
        trained_model_path = "/mnt/data/ZJX/MP/DiSparse-Multitask-Model-Compression/save_model/release_test/nyuv_2_3task/best_nyuv2_3_fin.pth"
    elif dataset == "cityscapes":
        trained_model_path = "/mnt/data/ZJX/MP/DiSparse-Multitask-Model-Compression/save_model/release_test/baseline_cityscapes/best_baseline_cityscapes.pth"
    orgin_dict = torch.load(trained_model_path)
    ## If the base_model is multi card trained. Otherwise, comment out the content.
    modified_state_dict = {}
    for key, value in orgin_dict.items():
        if key.startswith("module."):
            new_key = key[7:]  
            modified_state_dict[new_key] = value
        else:
            modified_state_dict[key] = value
    net.load_state_dict(modified_state_dict)
    # net.load_state_dict(orgin_dict)

    net = create_prune_model(dataset, ratio, num_batches, method, config, device, net, train_loader, selected_tasks)

    print(f"Saving the pruned model to {save_path}")
    torch.save(net.state_dict(), save_path)