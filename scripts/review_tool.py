"""
review_tool.py - 人工校验工具

命令行界面，逐个显示裁剪图像和 OCR 预测，用户可以确认或修改。
优先显示低置信度样本。

用法:
    conda activate paddle_gpu2
    python review_tool.py

操作:
    Enter     - 确认预测正确
    输入文本  - 修改为正确文本
    s         - 跳过，稍后再看
    q         - 保存并退出
"""

import json
import sys
import os
from pathlib import Path

# 尝试导入 GUI 相关库
try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False

# 配置
RESULTS_FILE = Path("e:/changsha_tts/results/initial_ocr_results.json")

# 合法 IPA 符号列表（用于输入提示）
VALID_IPA = [
    'p', 'pʰ', 'm', 'f', 't', 'tʰ', 'n', 'l',
    'ȵ', 'ɕ', 'tɕʰ', 'ɸ', 'k', 'kʰ', 'x', 'ŋ',
    's', 'tsʰ', 'z', 'ʃ', 'tʃʰ',
    'i', 'y', 'a', 'ɑ', 'ᴀ', 'u', 'o', 'ɤ', 'ə', 'ɿ', 'e',
    'õ', 'ɤ̃', 'iɪ̃', 'yẽ', 'ɛ', 'ãn',
]


def show_image(image_path):
    """显示图像（如果有 cv2）"""
    if HAS_CV2 and os.path.exists(image_path):
        img = cv2.imread(image_path)
        if img is not None:
            # 放大显示
            scale = 3
            h, w = img.shape[:2]
            img = cv2.resize(img, (w * scale, h * scale), interpolation=cv2.INTER_NEAREST)
            cv2.imshow("Review", img)
            cv2.waitKey(1)


def print_ipa_help():
    """打印 IPA 符号参考"""
    print("\n=== IPA 符号参考 ===")
    print("辅音: p pʰ m f t tʰ n l ȵ ɕ tɕʰ ɸ k kʰ x ŋ s tsʰ z ʃ tʃʰ")
    print("元音: i y a ɑ ᴀ u o ɤ ə ɿ e")
    print("鼻化: õ ɤ̃ iɪ̃ yẽ ɛ ãn")
    print("==================\n")


def run_review():
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stdin.reconfigure(encoding='utf-8')

    if not RESULTS_FILE.exists():
        print(f"错误: 未找到 OCR 结果 - {RESULTS_FILE}")
        print("请先运行 initial_ocr.py")
        return

    # 加载结果
    with open(RESULTS_FILE, 'r', encoding='utf-8') as f:
        results = json.load(f)

    # 过滤出未校验的
    unverified = [r for r in results if not r.get("verified")]
    # 按置信度排序（低优先）
    unverified.sort(key=lambda x: x.get("confidence", 0))

    if not unverified:
        print("所有样本已校验完成!")
        return

    print(f"待校验: {len(unverified)} / {len(results)}")
    print_ipa_help()
    print("操作: Enter=确认  输入文本=修改  s=跳过  q=退出  ?=帮助\n")

    reviewed_count = 0
    skipped = []

    for idx, item in enumerate(unverified):
        crop_path = item["crop_path"]
        text = item.get("text", "")
        confidence = item.get("confidence", 0)

        # 显示图像
        show_image(crop_path)

        # 显示信息
        print(f"[{idx + 1}/{len(unverified)}] 第 {item['page']} 页")
        print(f"  图像: {Path(crop_path).name}")
        print(f"  预测: {text}")
        print(f"  置信度: {confidence:.2%}")
        print(f"  > ", end="", flush=True)

        # 获取输入
        try:
            user_input = input().strip()
        except EOFError:
            break

        if user_input == 'q':
            break
        elif user_input == 's':
            skipped.append(item)
            print("  [跳过]\n")
            continue
        elif user_input == '?':
            print_ipa_help()
            skipped.append(item)  # 重新排队
            continue
        elif user_input == '':
            # 确认正确
            item["verified"] = True
            item["corrected_text"] = text
            reviewed_count += 1
            print("  [确认]\n")
        else:
            # 修改
            item["verified"] = True
            item["corrected_text"] = user_input
            reviewed_count += 1
            print(f"  [修改为: {user_input}]\n")

    # 关闭图像窗口
    if HAS_CV2:
        cv2.destroyAllWindows()

    # 保存结果
    with open(RESULTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    verified_total = sum(1 for r in results if r.get("verified"))
    print(f"\n本次校验: {reviewed_count} 个")
    print(f"总进度: {verified_total} / {len(results)} ({verified_total/len(results)*100:.1f}%)")
    print(f"结果已保存到: {RESULTS_FILE}")


if __name__ == "__main__":
    run_review()
