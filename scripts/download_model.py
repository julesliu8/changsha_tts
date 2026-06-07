"""
download_model.py - 下载 PaddleOCR 预训练模型

用法:
    python download_model.py
"""

import os
import tarfile
from pathlib import Path

try:
    import requests
except ImportError:
    print("请安装 requests: pip install requests")
    exit(1)

# 配置
MODEL_URL = "https://paddleocr.bj.bcebos.com/PP-OCRv4/chinese/ch_PP-OCRv4_rec_train.tar"
OUTPUT_DIR = Path("e:/changsha_tts/pretrain_models")
TAR_FILE = OUTPUT_DIR / "ch_PP-OCRv4_rec_train.tar"


def download_model():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 检查是否已下载
    model_dir = OUTPUT_DIR / "ch_PP-OCRv4_rec_train"
    if model_dir.exists() and (model_dir / "best_accuracy.pdparams").exists():
        print(f"模型已存在: {model_dir}")
        return

    print(f"下载预训练模型...")
    print(f"URL: {MODEL_URL}")

    # 下载
    response = requests.get(MODEL_URL, stream=True, timeout=60)
    response.raise_for_status()

    total_size = int(response.headers.get('content-length', 0))
    downloaded = 0

    with open(TAR_FILE, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)
            downloaded += len(chunk)
            if total_size:
                pct = downloaded / total_size * 100
                print(f"\r下载进度: {downloaded / 1024 / 1024:.1f} MB / {total_size / 1024 / 1024:.1f} MB ({pct:.1f}%)", end="")

    print(f"\n下载完成: {TAR_FILE}")

    # 解压
    print("解压模型...")
    with tarfile.open(TAR_FILE, 'r') as tar:
        tar.extractall(OUTPUT_DIR)

    # 删除 tar 文件
    TAR_FILE.unlink()

    print(f"模型解压到: {model_dir}")


if __name__ == "__main__":
    download_model()
