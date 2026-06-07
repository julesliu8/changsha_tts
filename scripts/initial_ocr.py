"""
initial_ocr.py - 使用预训练 PaddleOCR 对裁剪图像进行初始识别

生成伪标签和置信度，用于后续人工校验。

用法:
    conda activate paddle_gpu2
    python initial_ocr.py [start_page] [end_page]
"""

import json
import sys
from pathlib import Path
from paddleocr import PaddleOCR

# 配置
CROPS_DIR = Path("e:/changsha_tts/data/crops")
RESULTS_FILE = Path("e:/changsha_tts/results/initial_ocr_results.json")


def run_initial_ocr(start_page: int = None, end_page: int = None):
    sys.stdout.reconfigure(encoding='utf-8')

    # 初始化 OCR（使用默认中文模型，含识别）
    print("初始化 PaddleOCR...")
    ocr = PaddleOCR(use_angle_cls=False, lang='ch', show_log=False)

    # 获取所有裁剪图像目录
    page_dirs = sorted(CROPS_DIR.glob("page_*"))
    if not page_dirs:
        print(f"错误: 未找到裁剪图像 - {CROPS_DIR}")
        print("请先运行 detect_and_crop.py")
        return

    results = []

    for page_dir in page_dirs:
        page_num = int(page_dir.name.split('_')[1])

        if start_page and page_num < start_page:
            continue
        if end_page and page_num > end_page:
            continue

        crop_files = sorted(page_dir.glob("crop_*.png"))
        if not crop_files:
            continue

        print(f"第 {page_num} 页: {len(crop_files)} 个裁剪框")

        for crop_path in crop_files:
            # OCR 识别
            result = ocr.ocr(str(crop_path), cls=False, det=False)

            text = ""
            confidence = 0.0
            if result and result[0]:
                # det=False 时，result[0] 是 [(text, conf), ...]
                text = result[0][0][0]
                confidence = result[0][0][1]

            results.append({
                "page": page_num,
                "crop_path": str(crop_path),
                "text": text,
                "confidence": confidence,
                "verified": False,
                "corrected_text": None
            })

    # When a page range is supplied, preserve all existing review work outside it.
    if (start_page is not None or end_page is not None) and RESULTS_FILE.exists():
        with open(RESULTS_FILE, "r", encoding="utf-8") as f:
            existing = json.load(f)
        start = start_page if start_page is not None else 1
        end = end_page if end_page is not None else float("inf")
        preserved = [
            item for item in existing
            if not (start <= item.get("page", 0) <= end)
        ]
        results = preserved + results

    # Keep page order in the browser while retaining confidence for filtering.
    results.sort(key=lambda x: (x.get("page", 0), x.get("crop_path", "")))

    # 保存结果
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    # 统计
    new_results = [r for r in results if not r.get("verified")]
    low_conf = sum(1 for r in new_results if r["confidence"] < 0.8)
    print(f"\n完成! 结果文件共 {len(results)} 个文本框")
    print(f"低置信度 (<0.8): {low_conf} 个，需要优先校验")
    print(f"结果保存到: {RESULTS_FILE}")


if __name__ == "__main__":
    start_page = int(sys.argv[1]) if len(sys.argv) > 1 else None
    end_page = int(sys.argv[2]) if len(sys.argv) > 2 else None

    run_initial_ocr(start_page, end_page)
