import argparse
import copy
import os
import datetime
import shutil
import time
import yaml
import torch
import torch.distributed as dist
import torch.backends.cudnn as cudnn
from torch.nn.utils import prune
from torch.nn.parallel import DistributedDataParallel as DDP

from train import get_clients, main as fed_main
from models.hyperweight import HyperAggWeight, HyperCrossAttention
from utils import (
    create_results_dir,
    get_st_config,
    get_mt_config,
    set_seed,
    move_ckpt,
)
from aggregate import aggregate, update_hyperweight  # 以防后续需要直接引用（与 main 内一致）

SUPPORTED_MODULES = (torch.nn.Conv2d, torch.nn.Linear)


def collect_modules_for_pruning(model, scope="backbone"):
    """
    根据 scope 收集需要剪枝的 (module, 'weight') 列表。
    """
    import torch.nn as nn
    modules = []
    seen = set()

    base = model.module if hasattr(model, "module") else model

    def add_if_supported(m):
        if isinstance(m, SUPPORTED_MODULES) and hasattr(m, 'weight') and m.weight is not None:
            if id(m) not in seen:
                modules.append((m, 'weight'))
                seen.add(id(m))

    if scope in ("backbone", "all") and hasattr(base, "backbone"):
        for m in base.backbone.modules():
            add_if_supported(m)

    if scope in ("decoders", "all") and hasattr(base, "decoders"):
        dec_container = base.decoders
        # 统一拿到可迭代的解码器模块列表
        if isinstance(dec_container, dict):
            dec_iter = dec_container.values()
        elif isinstance(dec_container, nn.ModuleDict):
            dec_iter = dec_container.values()
        elif isinstance(dec_container, (list, tuple)):
            dec_iter = dec_container
        else:
            dec_iter = [dec_container]

        for dec_mod in dec_iter:
            # 保护：如果不是 nn.Module（异常结构），跳过
            if not isinstance(dec_mod, nn.Module):
                continue
            for m in dec_mod.modules():
                add_if_supported(m)

    return modules


def global_prune(modules, ratio, method="l1"):
    if ratio <= 0:
        return
    if method == "l1":
        prune.global_unstructured(
            modules,
            pruning_method=prune.L1Unstructured,
            amount=ratio,
        )
    elif method == "l2":
        class L2Unstructured(prune.BasePruningMethod):
            PRUNING_TYPE = "unstructured"
            def compute_mask(self, t, default_mask):
                # L2 -> 基于 (w^2) 排序
                w = t.abs().pow(2).flatten()
                k = int(len(w) * (1 - self.amount))
                if k <= 0:
                    return torch.zeros_like(t, dtype=t.dtype)
                thresh = w.kthvalue(k).values.item()
                mask = (t.abs().pow(2) > thresh).to(t.dtype)
                return mask
        prune.global_unstructured(
            modules,
            pruning_method=L2Unstructured,
            amount=ratio,
        )
    else:
        raise ValueError(f"Unsupported prune method {method}")


def calc_sparsity(model):
    base = model
    if hasattr(model, "module"):
        base = model.module
    total = 0
    zero = 0
    for m in base.modules():
        if isinstance(m, SUPPORTED_MODULES) and hasattr(m, 'weight') and m.weight is not None:
            w = m.weight.data
            total += w.numel()
            zero += (w == 0).sum().item()
    return zero / max(total, 1), zero, total


def remove_pruning_reparam(model):
    base = model
    if hasattr(model, "module"):
        base = model.module
    for m in base.modules():
        if isinstance(m, SUPPORTED_MODULES):
            if hasattr(m, "weight_orig"):
                try:
                    prune.remove(m, 'weight')
                except Exception:
                    pass


def protect_min_channels(model, min_ratio=0.05):
    """
    保护：对被大量裁剪后的 Conv2d，若非零权重通道占比过低，可选执行占位（此处仅统计+警告）。
    """
    base = model
    if hasattr(model, "module"):
        base = model.module
    warnings = []
    for m in base.modules():
        if isinstance(m, torch.nn.Conv2d) and hasattr(m, 'weight'):
            w = m.weight.data
            # 通道维度裁剪检测：统计每个输出通道是否全部为 0
            oc = w.shape[0]
            alive = (w.view(oc, -1).abs().sum(dim=1) > 0).float().sum().item()
            ratio = alive / oc
            if ratio < min_ratio:
                warnings.append(f"Conv2d({m.in_channels},{m.out_channels},k={m.kernel_size}) alive_channel_ratio={ratio:.4f}")
    return warnings


def log(msg, rank):
    if rank == 0:
        print(msg)
        import sys
        sys.stdout.flush()  # 强制刷新输出缓冲区
  
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config_path', type=str, required=True)
    parser.add_argument('--exp', type=str, required=True)
    parser.add_argument('--results_dir', type=str, required=True)

    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--wandb_name', type=str)
    parser.add_argument('--fp16', action='store_true')
    parser.add_argument('--save_vram', action='store_true')

    parser.add_argument('--max_rounds', type=int, default=100)
    parser.add_argument('--eval_freq', type=int, default=4)

    parser.add_argument('--encoder_agg', default='conflict_averse', help="none,fedavg")
    parser.add_argument('--ca_c', type=float, default=0.4)
    parser.add_argument('--enc_alpha_init', type=float, default=0.1)
    parser.add_argument('--decoder_agg', default='cross_attention', help="none,fedavg")
    parser.add_argument('--dec_beta_init', type=float, default=0.1)

    # 剪枝相关
    parser.add_argument('--prune_ratio', type=float, required=True, help='全局剪枝比例 0~1')
    parser.add_argument('--prune_scope', type=str, default='backbone', choices=['backbone', 'decoders', 'all'])
    parser.add_argument('--prune_method', type=str, default='l1', choices=['l1', 'l2'])
    parser.add_argument('--remove_prune', action='store_true', help='剪枝后移除 re-param 固化稀疏')
    parser.add_argument('--min_channels', type=float, default=0.02, help='单层最小存活通道比例告警阈值')
    parser.add_argument('--report_only', action='store_true', help='只执行剪枝与统计，不进入训练')

    args = parser.parse_args()

    with open(args.config_path, 'r') as f:
        exp_config = yaml.safe_load(f)
    exp_config = {**exp_config, **vars(args)}

    # DDP init
    set_seed(args.seed)
    dist.init_process_group('nccl', timeout=datetime.timedelta(0, 3600 * 2))
    local_rank = dist.get_rank()
    torch.cuda.set_device(local_rank)
    cudnn.benchmark = True

    # 输出目录
    if local_rank == 0:
        os.makedirs(args.results_dir, exist_ok=True)
        args.exp_dir, args.checkpoint_dir = create_results_dir(args.results_dir, args.exp)
        shutil.copy(args.config_path, os.path.join(args.exp_dir, 'config.yml'))
        if args.wandb_name is not None:
            import wandb
            wandb.init(project=args.wandb_name, id=args.exp, name=args.exp, config=exp_config)
    dist.barrier()

    # 生成 client 配置
    client_configs = {}
    if 'ST_Datasets' in exp_config:
        client_configs.update(get_st_config(exp_config['ST_Datasets'], local_rank))
    if 'MT_Datasets' in exp_config:
        client_configs.update(get_mt_config(exp_config['MT_Datasets'], local_rank))

    # 构建 clients
    all_clients, n_decoders = get_clients(args, exp_config['Model'], client_configs, local_rank)

    # 剪枝前 sparsity 统计
    for i, c in enumerate(all_clients):
        pre_sparsity, z, t = calc_sparsity(c['model'])
        log(f"[Client {i}] Pre-Prune sparsity: {pre_sparsity:.4f} ({z}/{t})", local_rank)

    # 逐 client 执行全局剪枝
    for i, c in enumerate(all_clients):
        modules = collect_modules_for_pruning(c['model'], scope=args.prune_scope)
        if len(modules) == 0:
            log(f"[Client {i}] No modules collected for pruning (scope={args.prune_scope}).", local_rank)
            continue
        log(f"[Client {i}] Start global pruning: modules={len(modules)}, ratio={args.prune_ratio}, method={args.prune_method}", local_rank)
        global_prune(modules, ratio=args.prune_ratio, method=args.prune_method)

        if args.remove_prune:
            remove_pruning_reparam(c['model'])
            log(f"[Client {i}] Prune re-param removed (weights fixed).", local_rank)

        warn_list = protect_min_channels(c['model'], min_ratio=args.min_channels)
        for w in warn_list:
            log(f"[Client {i}] WARN channel collapse: {w}", local_rank)

        post_sparsity, z, t = calc_sparsity(c['model'])
        log(f"[Client {i}] Post-Prune sparsity: {post_sparsity:.4f} ({z}/{t})", local_rank)

    # 仅报告则退出
    if args.report_only:
        if local_rank == 0:
            print("Report only. Exit after pruning.")
        dist.destroy_process_group()
        return

    # 构建超网络（与 train.py 中保持一致）
    hyperweight = {}
    if args.encoder_agg == "conflict_averse":
        hypernet = HyperAggWeight(K=len(all_clients), init_alpha=args.enc_alpha_init)
        if args.save_vram:
            hyperweight['enc'] = hypernet
        else:
            hyperweight['enc'] = DDP(hypernet.cuda(), device_ids=[local_rank])
        hyperweight['enc_optimizer'] = torch.optim.SGD(hypernet.parameters(), **exp_config['Hyperweight'])

    if args.decoder_agg == "cross_attention":
        dummy_decoder = all_clients[0]['model'].module.decoders
        hypernet = HyperCrossAttention(model=dummy_decoder, K=n_decoders, init_beta=args.dec_beta_init)
        if args.save_vram:
            hyperweight['dec'] = hypernet
        else:
            hyperweight['dec'] = DDP(hypernet.cuda(), device_ids=[local_rank])
        hyperweight['dec_optimizer'] = torch.optim.SGD(hypernet.parameters(), **exp_config['Hyperweight'])

    # 进入联邦训练
    fed_main(
        args=args,
        all_clients=all_clients,
        hyperweight=hyperweight,
        local_rank=local_rank,
    )
    dist.destroy_process_group()


if __name__ == "__main__":
    main()