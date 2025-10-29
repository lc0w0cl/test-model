import os
import torch
from torch.utils.data import DataLoader
from dataloaders import *
from scene_net import *
from loss import SceneNetLoss
from train import train

import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', type=str, help='dataset: choose between nyuv2_3, cityscapes, taskonomy', default="cityscapes")
    parser.add_argument('--dest', default='save_model', type=str, help='Destination Save Folder.')
    parser.add_argument('--batch_update', default=16, type=int, help='Batch update.')
    parser.add_argument('--net_name', default='ResNet34', type=str, help='net_name: choose between ResNet18, ResNet34, ResNet50, ResNet101, ResNet152')
    args = parser.parse_args()

    dataset = args.dataset
    dest  = os.path.join(args.dest, f'{dataset}_baseline')
    network_name = f"{dataset}_baseline"
    batch_update = args.batch_update
    backbone_name = args.net_name

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    os.makedirs(dest, exist_ok=True)
    os.makedirs(f"logs/{dataset}_baseline", exist_ok=True)
    log_file = open(f"logs/{dataset}_baseline/{network_name}.txt", "w")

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
    net = SceneNet(config.TASKS_NUM_CLASS, backbone_name).to(device)
    # if dataset == "taskonomy":
    #     net = nn.DataParallel(net, device_ids=[0, 1])

    criterion = SceneNetLoss(dataset, config.TASKS, config.TASKS_NUM_CLASS, config.LAMBDAS, device, config.DATA_ROOT)
    optimizer = torch.optim.Adam(net.parameters(), lr = config.INIT_LR, weight_decay = config.WEIGHT_DECAY)
    scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=config.DECAY_LR_FREQ, gamma=config.DECAY_LR_RATE)

    net = train(net, dataset, criterion, optimizer, scheduler, train_loader, test_loader, network_name, batch_update, max_iters=config.MAX_ITERS, log_file=log_file, save_model=True, method="baseline", dest=dest)

    from evaluation import SceneNetEval
    import warnings
    warnings.filterwarnings('ignore')
    evaluator = SceneNetEval(device, config.TASKS, config.TASKS_NUM_CLASS, config.IMAGE_SHAPE, dataset, config.DATA_ROOT)
    net.load_state_dict(torch.load(f"{dest}/best_{network_name}.pth"))
    net.eval()
    res = evaluator.get_final_metrics(net, test_loader)
    log_file.write(str(res))
    print(res)
    log_file.close()