"""
train.py - 启动 PaddleOCR 微调训练

用法:
    conda activate paddle_gpu2
    python train.py

注意:
    - 需要先下载预训练模型 (python download_model.py)
    - 需要先准备训练数据 (python prepare_train_data.py)
    - 需要克隆 PaddleOCR 仓库
"""

import subprocess
import sys
import os
from pathlib import Path

# 配置
PADDLEOCR_DIR = Path("e:/changsha_tts/PaddleOCR")
CONFIG_FILE = Path("e:/changsha_tts/configs/rec_changsha.yml")
PRETRAIN_MODEL = Path("e:/changsha_tts/pretrain_models/ch_PP-OCRv4_rec_train/student")


def check_requirements():
    """检查必要条件"""
    errors = []

    if not PADDLEOCR_DIR.exists():
        errors.append(f"PaddleOCR 仓库不存在: {PADDLEOCR_DIR}")
        errors.append("请运行: git clone https://github.com/PaddlePaddle/PaddleOCR.git e:/changsha_tts/PaddleOCR")

    if not PRETRAIN_MODEL.with_suffix(".pdparams").exists():
        errors.append(f"预训练模型不存在: {PRETRAIN_MODEL}")
        errors.append("请运行: python download_model.py")

    train_label = Path("e:/changsha_tts/data/rec_gt_train.txt")
    if not train_label.exists():
        errors.append(f"训练标签不存在: {train_label}")
        errors.append("请运行: python prepare_train_data.py")

    if errors:
        print("检查失败:")
        for e in errors:
            print(f"  - {e}")
        return False

    return True


def run_training(epoch_num=None, resume=False):
    sys.stdout.reconfigure(encoding='utf-8')

    if not check_requirements():
        return

    print("启动训练...")
    print(f"配置文件: {CONFIG_FILE}")
    checkpoint = Path("output/rec_changsha/latest")
    print(f"{'续训模型' if resume else '预训练模型'}: {checkpoint if resume else PRETRAIN_MODEL}")

    # 构建训练命令
    cmd = [
        sys.executable,
        str(PADDLEOCR_DIR / "tools" / "train.py"),
        "-c", str(CONFIG_FILE),
        "-o",
    ]
    if resume:
        cmd.append(f"Global.checkpoints={checkpoint}")
    else:
        cmd.append(f"Global.pretrained_model={PRETRAIN_MODEL}")
    if epoch_num is not None:
        cmd.append(f"Global.epoch_num={epoch_num}")

    print(f"\n命令: {' '.join(cmd)}\n")

    # 运行训练
    runtime_home = Path(".runtime-home")
    runtime_home.mkdir(exist_ok=True)
    env = os.environ.copy()
    env["USERPROFILE"] = str(runtime_home)
    env["HOME"] = str(runtime_home)
    env["PYTHONIOENCODING"] = "utf-8"

    subprocess.run(cmd, cwd=str(PADDLEOCR_DIR), check=True, env=env)


if __name__ == "__main__":
    epoch_num = int(sys.argv[1]) if len(sys.argv) > 1 else None
    resume = "--resume" in sys.argv[2:]
    run_training(epoch_num, resume=resume)
