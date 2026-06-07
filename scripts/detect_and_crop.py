"""
detect_and_crop.py - 使用 PaddleOCR 检测文本框并裁剪

用法:
    conda activate paddle_gpu2
    python detect_and_crop.py [start_page] [end_page]

示例:
    python detect_and_crop.py           # 处理所有页面图像
    python detect_and_crop.py 1 10      # 处理第 1-10 页
"""

import cv2
import numpy as np
import json
import os
import sys
from pathlib import Path
from paddleocr import PaddleOCR

# 配置
IMAGES_DIR = Path("e:/changsha_tts/data/images")
CROPS_DIR = Path("e:/changsha_tts/data/crops")
RESULTS_FILE = Path("e:/changsha_tts/data/detection_results.json")

# 裁剪时的 padding（像素）
PADDING = 4


def init_ocr():
    """初始化 PaddleOCR（检测+识别模式，但我们只用检测结果）"""
    print("初始化 PaddleOCR...")
    ocr = PaddleOCR(
        use_angle_cls=False,
        lang='ch',
        show_log=False
    )
    return ocr


def detect_and_crop_page(ocr, image_path: Path, crops_dir: Path, page_num: int):
    """检测单页的文本框并裁剪"""

    # 读取图像
    img = cv2.imread(str(image_path))
    if img is None:
        print(f"  警告: 无法读取图像 - {image_path}")
        return []

    height, width = img.shape[:2]

    # 检测文本框（使用完整 OCR，但只取检测结果）
    result = ocr.ocr(str(image_path), cls=False)

    if result is None or len(result) == 0 or result[0] is None:
        print(f"  第 {page_num} 页: 未检测到文本框")
        return []

    boxes_data = result[0]
    print(f"  第 {page_num} 页: 检测到 {len(boxes_data)} 个文本框")

    # 创建页面的裁剪目录
    page_crops_dir = crops_dir / f"page_{page_num:04d}"
    page_crops_dir.mkdir(parents=True, exist_ok=True)

    page_results = []

    for idx, item in enumerate(boxes_data):
        # 完整 OCR 模式下，item = [box, (text, confidence)]
        box = np.array(item[0], dtype=np.int32)
        text = item[1][0] if item[1] else ""
        score = item[1][1] if item[1] else 0.0

        # 获取边界框
        x_min = max(0, int(box[:, 0].min()) - PADDING)
        x_max = min(width, int(box[:, 0].max()) + PADDING)
        y_min = max(0, int(box[:, 1].min()) - PADDING)
        y_max = min(height, int(box[:, 1].max()) + PADDING)

        # 裁剪
        crop = img[y_min:y_max, x_min:x_max]

        # 保存裁剪图像
        crop_filename = f"crop_{idx:04d}.png"
        crop_path = page_crops_dir / crop_filename
        cv2.imwrite(str(crop_path), crop)

        # 记录结果
        page_results.append({
            "page": page_num,
            "index": idx,
            "box": box.tolist(),
            "bbox": [x_min, y_min, x_max, y_max],
            "crop_path": str(crop_path.relative_to(crops_dir.parent)),
            "width": x_max - x_min,
            "height": y_max - y_min,
            "text": text,
            "confidence": score
        })

    return page_results


def detect_and_crop_all(images_dir: Path, crops_dir: Path, start_page: int = None, end_page: int = None):
    """处理所有页面图像"""

    crops_dir.mkdir(parents=True, exist_ok=True)

    # 获取所有页面图像
    image_files = sorted(images_dir.glob("page_*.png"))
    if not image_files:
        print(f"错误: 未找到页面图像 - {images_dir}")
        print("请先运行 extract_pages.py")
        return

    total_pages = len(image_files)
    print(f"共找到 {total_pages} 个页面图像")

    # 确定处理范围
    start = start_page if start_page is not None else 1
    end = end_page if end_page is not None else total_pages
    start = max(1, min(start, total_pages))
    end = max(start, min(end, total_pages))

    print(f"处理第 {start} - {end} 页...")

    # 初始化 OCR
    ocr = init_ocr()

    all_results = []

    for image_path in image_files:
        # 从文件名提取页码
        page_num = int(image_path.stem.split('_')[1])

        if page_num < start or page_num > end:
            continue

        page_results = detect_and_crop_page(ocr, image_path, crops_dir, page_num)
        all_results.extend(page_results)

    # 保存检测结果
    with open(RESULTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)

    print(f"\n完成! 共裁剪 {len(all_results)} 个文本框")
    print(f"检测结果保存到: {RESULTS_FILE}")


if __name__ == "__main__":
    start_page = int(sys.argv[1]) if len(sys.argv) > 1 else None
    end_page = int(sys.argv[2]) if len(sys.argv) > 2 else None

    detect_and_crop_all(IMAGES_DIR, CROPS_DIR, start_page, end_page)
