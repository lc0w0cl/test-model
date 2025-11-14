import os
import torch
from torch.utils.data import DataLoader
import torch.nn as nn
from dataloaders import *
from scene_net import *
from loss import SceneNetLoss
from train import train

from evaluation import SceneNetEval

import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', type=str, help='dataset: choose between nyuv2_3, cityscapes, taskonomy', default="cityscapes")
    parser.add_argument('--method', type=str, help='method name', default="prune_pt")
    parser.add_argument('--ratio',type=int, help='percentage of sparsity level', default=90)
    parser.add_argument('--dest', default='save_model', type=str, help='Destination Save Folder.')
    parser.add_argument('--batch_update', default=16, type=int, help='Batch update.')
    parser.add_argument('--net_name', default='ResNet34', type=str, help='net_name: choose between ResNet18, ResNet34, ResNet50, ResNet101, ResNet152')
    args = parser.parse_args()

    dataset = args.dataset
    ratio = args.ratio
    batch_update = args.batch_update
    method = args.method
    dest  = os.path.join(args.dest, dataset)
    backbone_name = args.net_name

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    network_name = f"{dataset}_{method}_{ratio}"

    os.makedirs(dest, exist_ok=True)
    os.makedirs(f"logs/{dataset}", exist_ok=True)
    log_file = open(f"logs/{dataset}/{network_name}.txt", "w")

    if dataset == "nyuv2_3":
        from config_nyuv2_3task import Config
        config = Config()
        train_dataset = NYU_v2(config.DATA_ROOT, 'train', crop_h=config.CROP_H, crop_w=config.CROP_W)
        train_loader = DataLoader(train_dataset, batch_size = config.BATCH_SIZE, num_workers = 8, shuffle=True, pin_memory=True)
        test_dataset = NYU_v2(config.DATA_ROOT, 'test')
        test_loader = DataLoader(test_dataset, batch_size = 1, num_workers = 8, shuffle=True, pin_memory=True)
    elif dataset == "cityscapes":
        from config_cityscapes import Config
        config = Config()
        train_dataset = CityScapes(config.DATA_ROOT, 'train', crop_h=config.CROP_H, crop_w=config.CROP_W)
        train_loader = DataLoader(train_dataset, batch_size = config.BATCH_SIZE, num_workers = 8, shuffle=True, pin_memory=True)
        test_dataset = CityScapes(config.DATA_ROOT, 'test')
        test_loader = DataLoader(test_dataset, batch_size = 1, num_workers = 8, shuffle=True, pin_memory=True)
    elif dataset == "taskonomy":
        from config_taskonomy import Config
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

    net = SceneNet(config.TASKS_NUM_CLASS, backbone_name).to(device)

    import torch.nn.utils.prune as prune
    # import torch.nn.functional as F
    from prune_utils import print_sparsity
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

    net = train(net, dataset, criterion, optimizer, scheduler, train_loader, test_loader, network_name, batch_update, max_iters = config.RETRAIN_EPOCH, save_model=True, log_file=log_file, method=method, dest=dest)
    print_sparsity(net)
    # torch.save(net.state_dict(), f"{dest}/final_{network_name}.pth")

    evaluator = SceneNetEval(device, config.TASKS, config.TASKS_NUM_CLASS, config.IMAGE_SHAPE, dataset, config.DATA_ROOT)
    print(f"模型压缩完成，模型路径：{dest}/best_{network_name}.pth")
    net.load_state_dict(torch.load(f"{dest}/best_{network_name}.pth"))
    net.eval()
    res = evaluator.get_final_metrics(net, test_loader)

    log_file.write(str(res))
    print(res)
    log_file.close()