import os
import argparse
import yaml
import torch
import numpy as np
from PIL import Image
import matplotlib.pyplot as plt

from models.build_models import build_model
from utils import get_mt_config

# -----------------------
# 文本到任务的匹配
# -----------------------
TASK_ALIASES = {
    'semseg': ['semseg', 'seg', 'segmentation', '语义', '语义分割'],
    'normals': ['normals', 'normal', '法线'],
    'edge': ['edge', 'edge detection', '边缘', '边缘检测'],
    'depth': ['depth', '深度']
}
ALL_TASKS = ['semseg', 'normals', 'edge', 'depth']


def match_task_from_text(text: str):
    text_low = text.lower()
    for task, keys in TASK_ALIASES.items():
        for k in keys:
            if k.lower() in text_low:
                return task
    return 'semseg'


def build_color_palette(num_classes=256):
    palette = [0] * (num_classes * 3)
    for i in range(num_classes):
        palette[3 * i + 0] = (37 * i) % 256
        palette[3 * i + 1] = (17 * i) % 256
        palette[3 * i + 2] = (29 * i) % 256
    return palette


def postprocess_and_save(task, tensor_output, save_path):
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    data = tensor_output.detach().cpu()
    if task == 'semseg':
        if data.dim() == 3:
            pred = torch.argmax(data, dim=0).byte()
        else:
            pred = data.byte()
        img = Image.fromarray(pred.numpy(), mode='P')
        img.putpalette(build_color_palette())
        img.save(save_path)
    elif task == 'normals':
        if data.shape[0] != 3:
            raise ValueError("Normals 输出应为 3xHxW")
        n = torch.clamp(data, -1, 1)
        n = (n + 1) / 2.0
        n_img = (n * 255).byte().permute(1, 2, 0).numpy()
        Image.fromarray(n_img).save(save_path)
    elif task == 'edge':
        if data.dim() == 3:
            edge_map = torch.sigmoid(data[0])
        else:
            edge_map = torch.sigmoid(data)
        edge_map = (edge_map * 255).byte().numpy()
        Image.fromarray(edge_map).save(save_path)
    elif task == 'depth':
        if data.dim() == 3:
            d = data[0]
        else:
            d = data
        d = torch.nan_to_num(d, nan=0.0, posinf=0.0, neginf=0.0)
        d_min, d_max = float(d.min()), float(d.max())
        if d_max - d_min < 1e-6:
            d_norm = torch.zeros_like(d)
        else:
            d_norm = (d - d_min) / (d_max - d_min)
        depth_img = (d_norm * 255).byte().numpy()
        Image.fromarray(depth_img).save(save_path)
    else:
        raise ValueError(f"未知任务: {task}")


def apply_val_transform(img_path, val_transform):
    # 原来直接放入 PIL Image，会在 Normalize 中失败
    img = Image.open(img_path).convert('RGB')
    img = np.asarray(img, dtype=np.float32)          # 关键：转成 float32
    sample = {'image': img}
    sample = val_transform(sample)                   # 复用验证期 transforms: Normalize -> PadImage -> AddIgnoreRegions -> ToTensor
    return sample

def filter_model_by_blocks(model, keywords_to_remove):
    """
    根据关键词列表删除多个缩进的代码块
    
    Args:
        model: 要过滤的模型
        keywords_to_remove: 需要删除的代码块关键词列表
    """
    # 确保 keywords_to_remove 是列表格式
    if isinstance(keywords_to_remove, str):
        keywords_to_remove = [keywords_to_remove]
    
    model_str = str(model)
    lines = model_str.split('\n')
    filtered_lines = []
    skip_block = False
    block_indent = -1
    
    for line in lines:
        # 计算当前行的缩进级别
        current_indent = len(line) - len(line.lstrip())
        
        # 检查是否找到需要删除的代码块的开始（检查任意关键词）
        if not skip_block:
            for keyword in keywords_to_remove:
                if keyword.lower() in line.lower():
                    skip_block = True
                    block_indent = current_indent
                    break
            if skip_block:
                continue
        
        # 如果当前在跳过的块中
        if skip_block:
            # 如果遇到一个缩进级别小于等于块开始行的非空行，说明块结束了
            if current_indent <= block_indent and line.strip():
                skip_block = False
                # 这个非空行应该被包含（因为它不属于被删除的块）
                filtered_lines.append(line)
            # 继续跳过块内的所有行
            continue
        
        # 正常行加入结果
        filtered_lines.append(line)
    
    return '\n'.join(filtered_lines)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', required=True, help='配置文件 (如 configs/nyud_mt.yml)')
    parser.add_argument('--checkpoint', required=True, help='训练生成的 checkpoint.pth 路径')
    parser.add_argument('--image', required=True, help='任意输入图像路径（不必在数据集中）')
    parser.add_argument('--task_text', required=True, help='文本描述，用于决定显示哪个任务结果')
    parser.add_argument('--output_dir', required=True, help='保存所有任务输出的目录')
    parser.add_argument('--device', default='cuda:0')
    parser.add_argument('--display', action='store_true', help='是否用 matplotlib 显示所选任务')
    args = parser.parse_args()

    if not os.path.exists(args.image):
        raise ValueError(f"输入图像不存在: {args.image}")

    with open(args.config, 'r') as f:
        exp_config = yaml.safe_load(f)

    if 'MT_Datasets' not in exp_config:
        raise ValueError("配置中未找到 MT_Datasets")
    mt_configs = get_mt_config(exp_config['MT_Datasets'])
    if 'nyud' not in mt_configs:
        raise ValueError("未找到 nyud 配置")

    nyud_cfg = mt_configs['nyud']
    tasks = [t for t, c in nyud_cfg['task_dict'].items() if c > 0]
    tasks = [t for t in ALL_TASKS if t in tasks]
    if len(tasks) == 0:
        raise ValueError("未找到任务集合")

    device = torch.device(args.device)
    model = build_model(tasks, 'nyud', **exp_config['Model']).to(device)
    model.eval()

    ckpt = torch.load(args.checkpoint, map_location='cpu')
    # 兼容 list 或 dict 格式
    if isinstance(ckpt, dict) and 0 in ckpt:
        state_dict = ckpt[0]
    elif isinstance(ckpt, list):
        state_dict = ckpt[0]
    else:
        # 若直接保存 state_dict
        state_dict = ckpt
    model.load_state_dict(state_dict, strict=True)
    print("[Info] 模型权重已加载.")
    # print('原始模型结构：')
    # print(model)
    print('模型激活结构：')
    filtered_model_str = filter_model_by_blocks(model, ["normals", "edge", 'depth'])
    print(filtered_model_str)

    # 直接对输入图像做 val_transform
    val_transform = nyud_cfg['val_transforms']
    sample = apply_val_transform(args.image, val_transform)
    image_tensor = sample['image'].unsqueeze(0).to(device)

    with torch.no_grad():
        outputs = model(image_tensor)

    os.makedirs(args.output_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(args.image))[0]
    saved_paths = {}
    for task in tasks:
        out = outputs[task][0]
        save_path = os.path.join(args.output_dir, f"{base_name}_{task}.png")
        postprocess_and_save(task, out, save_path)
        saved_paths[task] = save_path

    selected_task = match_task_from_text(args.task_text)
    if selected_task not in tasks:
        print(f"[Warn] 文本匹配到的任务 {selected_task} 不在模型任务列表，回退 {tasks[0]}")
        selected_task = tasks[0]

    print("[Info] 所有任务结果已保存：")
    for t, p in saved_paths.items():
        print(f"  {t}: {p}")
    print(f"[Info] 展示任务: {selected_task} -> {saved_paths[selected_task]}")

    if args.display:
        img_show = Image.open(saved_paths[selected_task]).convert('RGB')
        plt.figure(figsize=(6, 6))
        plt.imshow(img_show)
        plt.title(f"Task: {selected_task}")
        plt.axis('off')
        plt.show()


if __name__ == '__main__':
    main()