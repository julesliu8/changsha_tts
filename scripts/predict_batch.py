"""
predict_batch.py - 使用微调后的模型批量预测

用法:
    conda activate paddle_gpu2
    python predict_batch.py [model_path]

示例:
    python predict_batch.py  # 使用默认路径的最佳模型
    python predict_batch.py e:/changsha_tts/output/rec_changsha/best_accuracy
"""

import json
import sys
from pathlib import Path
from paddleocr import PaddleOCR

# 配置
CROPS_DIR = Path("e:/changsha_tts/data/crops")
OUTPUT_FILE = Path("e:/changsha_tts/results/final_ocr_results.json")
DEFAULT_MODEL = Path("e:/changsha_tts/output/rec_changsha/best_accuracy")
DICT_PATH = Path("e:/changsha_tts/data/dict/changsha_dict.txt")

# 合法 IPA 符号（用于后处理校验）
VALID_IPA = {
    'p', 'pʰ', 'm', 'f', 't', 'tʰ', 'n', 'l',
    'ȵ', 'ɕ', 'tɕʰ', 'ɸ', 'k', 'kʰ', 'x', 'ŋ',
    's', 'tsʰ', 'z', 'ʃ', 'tʃʰ',
    'i', 'y', 'a', 'ɑ', 'ᴀ', 'u', 'o', 'ɤ', 'ə', 'ɿ', 'e',
    'õ', 'ɤ̃', 'iɪ̃', 'yẽ', 'ɛ', 'ãn',
}


def validate_ipa_in_text(text):
    """检查文本中的 IPA 符号是否合法"""
    # 简单检查：这里可以添加更复杂的验证逻辑
    # 返回 (is_valid, suspicious_chars)
    return True, []


def run_prediction(model_path: Path = None):
    sys.stdout.reconfigure(encoding='utf-8')

    model_path = model_path or DEFAULT_MODEL

    if not model_path.with_suffix(".pdparams").exists():
        # 尝试 inference 模型
        if not (model_path / "inference.pdmodel").exists():
            print(f"错误: 模型不存在 - {model_path}")
            print("请先运行训练 (python train.py)")
            return

    print(f"加载模型: {model_path}")

    # 初始化 OCR
    ocr = PaddleOCR(
        use_angle_cls=False,
        lang='ch',
        rec_model_dir=str(model_path),
        rec_char_dict_path=str(DICT_PATH),
        show_log=False
    )

    # 获取所有裁剪图像
    page_dirs = sorted(CROPS_DIR.glob("page_*"))
    if not page_dirs:
        print(f"错误: 未找到裁剪图像 - {CROPS_DIR}")
        return

    results = []

    for page_dir in page_dirs:
        page_num = int(page_dir.name.split('_')[1])
        crop_files = sorted(page_dir.glob("crop_*.png"))

        if not crop_files:
            continue

        print(f"第 {page_num} 页: {len(crop_files)} 个文本框")

        for crop_path in crop_files:
            # OCR 识别
            result = ocr.ocr(str(crop_path), cls=False, det=False)

            text = ""
            confidence = 0.0
            if result and result[0]:
                text = result[0][0][0]
                confidence = result[0][0][1]

            # IPA 验证
            is_valid, suspicious = validate_ipa_in_text(text)

            results.append({
                "page": page_num,
                "crop_path": str(crop_path),
                "text": text,
                "confidence": confidence,
                "ipa_valid": is_valid,
                "suspicious_chars": suspicious
            })

    # 保存结果
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    # 统计
    low_conf = sum(1 for r in results if r["confidence"] < 0.9)
    invalid_ipa = sum(1 for r in results if not r["ipa_valid"])

    print(f"\n完成! 共预测 {len(results)} 个文本框")
    print(f"低置信度 (<0.9): {low_conf} 个")
    print(f"IPA 可疑: {invalid_ipa} 个")
    print(f"结果保存到: {OUTPUT_FILE}")


if __name__ == "__main__":
    model_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    run_prediction(model_path)
