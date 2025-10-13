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
    parser.add_argument('--eval_type', default='baseline', type=str, help='choose between baseline, pruning.')
    parser.add_argument('--ratio', default=90, type=float, help='pruning ratio.')
    args = parser.parse_args()

    dataset = args.dataset
    if args.eval_type == "baseline":
        dest  = os.path.join(args.dest, f'{dataset}_baseline')
        network_name = f"{dataset}_baseline"
    elif args.eval_type == "pruning":
        dest  = os.path.join(args.dest, f'{dataset}')
        network_name = f"best_{dataset}_prune_pt_{args.ratio}.pth"

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    os.makedirs(dest, exist_ok=True)
    os.makedirs(f"logs/{dataset}_baseline", exist_ok=True)
    log_file = open(f"logs/{dataset}_baseline/{network_name}.txt", "w")

    if dataset == "nyuv2_3":
        from config_nyuv2_3task import Config
        config = Config()
        test_dataset = NYU_v2(config.DATA_ROOT, 'test')
        test_loader = DataLoader(test_dataset, batch_size = 1, num_workers = 8, shuffle=True, pin_memory=True)
    elif dataset == "cityscapes":
        from config_cityscapes import Config
        config = Config()
        test_dataset = CityScapes(config.DATA_ROOT, 'test')
        test_loader = DataLoader(test_dataset, batch_size = 1, num_workers = 8, shuffle=True, pin_memory=True)
    elif dataset == "taskonomy":
        from config_taskonomy import Config
        config = Config()
        test_dataset = Taskonomy(config.DATA_ROOT, 'test')
        test_loader = DataLoader(test_dataset, batch_size = config.BATCH_SIZE, num_workers = 8, shuffle=True, pin_memory=True)
    else:
        print("Unrecognized Dataset Name.")
        exit()

    ####################################
    # It is mainly realized by freezing the parameters of unselected tasks and eliminating the loss function of unselected tasks.
    # The elimination of unselected task loss function is mainly realized by adding the number '0 to 4' in the criterion_task parameter.
    # 0 to 4 correspond to task 1 to task 5, respectively.
    ##########################
    net = SceneNet(config.TASKS_NUM_CLASS, config.BACKBONE_NAME).to(device)
    # if dataset == "taskonomy":
    #     net = nn.DataParallel(net, device_ids=[0, 1])

    from evaluation import SceneNetEval
    import warnings
    warnings.filterwarnings('ignore')
    evaluator = SceneNetEval(device, config.TASKS, config.TASKS_NUM_CLASS, config.IMAGE_SHAPE, dataset, config.DATA_ROOT)
    net.load_state_dict(torch.load(f"{dest}/{network_name}.pth"))
    net.eval()
    res = evaluator.get_final_metrics(net, test_loader)
    log_file.write(str(res))
    print(res)
    log_file.close()