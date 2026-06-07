"""
extract_pages.py - 从 PDF 提取页面图像

用法:
    conda activate paddle_gpu2
    python extract_pages.py [start_page] [end_page]

示例:
    python extract_pages.py           # 提取所有页面
    python extract_pages.py 1 10      # 提取第 1-10 页
"""

import fitz  # PyMuPDF
import os
import sys
from pathlib import Path

# 配置
PDF_PATH = Path("e:/changsha_tts/changsha.pdf")
OUTPUT_DIR = Path("e:/changsha_tts/data/images")
DPI_SCALE = 2  # 分辨率倍数，2x = 144 DPI


def extract_pages(pdf_path: Path, output_dir: Path, start_page: int = None, end_page: int = None):
    """从 PDF 提取页面为 PNG 图像"""

    if not pdf_path.exists():
        print(f"错误: PDF 文件不存在 - {pdf_path}")
        return

    output_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    print(f"PDF 共 {total_pages} 页")

    # 确定提取范围
    start = start_page if start_page is not None else 1
    end = end_page if end_page is not None else total_pages

    # 确保范围有效
    start = max(1, min(start, total_pages))
    end = max(start, min(end, total_pages))

    print(f"提取第 {start} - {end} 页...")

    # 渲染矩阵（控制分辨率）
    matrix = fitz.Matrix(DPI_SCALE, DPI_SCALE)

    for page_num in range(start - 1, end):  # fitz 页码从 0 开始
        page = doc[page_num]

        # 渲染为图像
        pix = page.get_pixmap(matrix=matrix)

        # 保存为 PNG
        output_path = output_dir / f"page_{page_num + 1:04d}.png"
        pix.save(str(output_path))

        print(f"  第 {page_num + 1} 页 -> {output_path.name} ({pix.width}x{pix.height})")

    doc.close()
    print(f"\n完成! 共提取 {end - start + 1} 页到 {output_dir}")


if __name__ == "__main__":
    start_page = int(sys.argv[1]) if len(sys.argv) > 1 else None
    end_page = int(sys.argv[2]) if len(sys.argv) > 2 else None

    extract_pages(PDF_PATH, OUTPUT_DIR, start_page, end_page)
