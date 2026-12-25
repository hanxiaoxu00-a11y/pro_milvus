# -*- coding: utf-8 -*-
# =============================================================================
# 普通 PDF 解析脚本（pypdf 纯文本提取）
#
# 功能说明：
#   1. 用 pypdf 读取 PDF 每一页的文本层；
#   2. 每页文本前加页码标记，便于后续切分和检索；
#   3. 提取每页内嵌图片，保存到 output/文档名/images/；
#   4. 不做 OCR、不做版面分析、不还原阅读顺序；
#      对图片型（无文本层）扫描件，extract_text() 返回空字符串。
#
# 依赖：pypdf
# 运行：直接执行本文件，批量解析 DATA_DIR 下的 PDF
# =============================================================================

from pathlib import Path

from pypdf import PdfReader


# 项目根目录：当前文件往上两层
PROJECT_DIR = Path(__file__).resolve().parents[2]
# 数据目录
DATA_DIR = PROJECT_DIR / "rag_01" / "data"
# 输出目录
OUTPUT_DIR = PROJECT_DIR / "rag_01" / "data" / "output"


def save_images(page, page_number, image_dir):
    """保存当前 PDF 页中的图片并返回数量。"""
    count = 0

    # 遍历当前页包含的所有图片对象，index 从 1 开始
    for index, image in enumerate(page.images, start=1):
        # 确保图片目录存在（存在则忽略）
        image_dir.mkdir(parents=True, exist_ok=True)

        # 生成图片文件名：page_页码_序号_原文件名
        # 例如 page_001_01_image1.png
        name = "page_{:03d}_{:02d}_{}".format(page_number, index, Path(image.name).name)

        # 把图片二进制数据写入文件
        (image_dir / name).write_bytes(image.data)
        count += 1

    # 返回本页保存的图片数量
    return count


def parse_pdf(file_path, output_dir=OUTPUT_DIR):
    """返回普通 PDF 的文本，并将图片保存到 output。"""
    # 统一转成 Path 对象
    file_path = Path(file_path)

    # 用 pypdf 打开 PDF
    reader = PdfReader(str(file_path))

    # 收集每页文本
    pages = []

    # 图片保存目录：output/文档名/images
    image_dir = output_dir / file_path.stem / "images"

    # 遍历每一页，number 从 1 开始
    for number, page in enumerate(reader.pages, start=1):
        # 提取当前页文本层；无文本层时返回空字符串，strip 去掉首尾空白
        text = (page.extract_text() or "").strip()

        # 在文本前加页码标记，便于后续切分和检索定位
        pages.append("--- 第 {} 页 ---\n{}".format(number, text))

        # 提取并保存当前页的内嵌图片
        save_images(page, number, image_dir)

    # 用空行拼接所有页，返回全文
    return "\n\n".join(pages)


def main():
    # 批量测试 DATA_DIR 下的指定 PDF 文件
    for file_path in DATA_DIR.rglob("扫描件_检索增强生成综述.pdf"):
        # 调用解析函数拿到文本
        text = parse_pdf(file_path)

        # 打印解析出的文本内容
        print("解析出的文本的内容:", text)

        # 打印解析完成信息和字符数
        print("PyPDF 解析完成：{}，共 {} 个字符".format(file_path.name, len(text)))


if __name__ == "__main__":
    main()