# -*- coding: utf-8 -*-
# =============================================================================
# 使用 MinerU 解析复杂 PDF（扫描件 / 无文本层）
#
# 功能说明：
#   1. 通过 Qwen 视觉模型（qwen-vl 系列）做版面分析与 OCR；
#   2. 解析 PDF 后返回 Markdown 文本；
#   3. 将解析出的图片外置保存到 output/文档名/ 下；
#   4. 对图片路径做安全校验，防止路径穿越；
#   5. 对比 pypdf 等纯文本提取工具，MinerU 能识别图片型 PDF 中的文字。
#
# 依赖：mineru、docvortex、python-dotenv
# 配置：.env 中需设置 ALIYUN_API_KEY（可选 QWEN_MODEL、QWEN_BASE_URL）
# 运行：直接执行本文件，解析 DATA_DIR 下的扫描件 PDF
# =============================================================================
"""MinerU 解析 PDF 的核心优势（对比 pypdf 等纯文本提取工具）。

1. 版面分析：自动识别标题、正文、表格、图片、公式等区域，而非把整页文字线性倒出；
2. 阅读顺序还原：对双栏、混排等复杂版面，能恢复正确的阅读顺序；
3. OCR 识别：图片型（扫描件、无文本层）的 PDF 也能识别出文字；
4. 公式识别：数学公式可转换为 LaTeX；
5. 结构化输出：解析结果以 Markdown 形式返回，图片、表格单独外置保存。
"""

import os
from pathlib import Path, PurePosixPath

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "rag_01" / "data"
OUTPUT_DIR = PROJECT_DIR / "rag_01" / "data" / "output"


def get_vlm_config():
    """从 .env 读取 OpenAI 兼容的 Qwen 视觉模型配置。

    MinerU 的 VLM 阶段需要视觉模型做版面识别与 OCR，
    因此 model 必须是 qwen-vl 系列，不能用纯文本的 qwen-plus。
    """
    from mineru.config import VlmConfig

    load_dotenv()
    values = {
        "server_url": os.getenv(
            "QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
        ).strip(),
        "api_key": os.getenv("ALIYUN_API_KEY", "").strip(),
        "model": os.getenv("QWEN_MODEL", "qwen-vl-ocr").strip(),
    }
    if not all(values.values()):
        raise RuntimeError("请在 .env 中配置 ALIYUN_API_KEY（可选：QWEN_MODEL、QWEN_BASE_URL）")
    return VlmConfig(**values)


def parse_pdf(file_path, output_dir=OUTPUT_DIR):
    """使用 MinerU 返回复杂 PDF 文本，并保存解析出的图片。"""

    # 设置环境变量：MinerU 的小模型后端用 Torch，避免 Windows 下 ONNX 原生运行库的兼容问题
    # setdefault 表示如果外部已经设置过这个变量，就不覆盖
    os.environ.setdefault("MINERU_MODEL_SMALL_BACKEND", "torch")

    try:
        # 从 docvortex 导入 materialize_middle，用于把 middle_json 里的图片拆出来外置
        from docvortex.export import materialize_middle

        # 从 mineru.parser 导入解析器类和解析结果类
        from mineru.parser import MinerUParser, ParseResult
    except ImportError as error:
        # 如果上面任一导入失败，说明缺依赖，抛出一个带提示信息的 RuntimeError
        raise RuntimeError("请先运行：uv sync --extra mineru") from error

    # 把传入的 file_path 统一转成 pathlib.Path 对象，方便后续取文件名、拼接路径
    file_path = Path(file_path)

    # 创建 MinerU 解析器：tier="standard" 表示标准档位；
    # vlm_config 来自 get_vlm_config()，提供视觉模型（做版面识别和 OCR）的 API 配置
    parser = MinerUParser(tier="standard", vlm_config=get_vlm_config())

    try:
        # 调用解析器真正解析 PDF，返回 ParseResult 对象（内含 middle_json 等结果）
        result = parser.parse(file_path)
    except Exception as error:
        # 如果异常信息里包含 invalid_api_key，说明 Qwen API Key 有问题，转成更明确的提示
        if "invalid_api_key" in str(error):
            raise RuntimeError("Qwen API Key 无效，请检查 .env 中的 ALIYUN_API_KEY") from error
        # 其他异常原样抛出，不吞掉
        raise

    # 把 middle_json 里的图片“实体化”拆出来：
    # middle_json 是处理后的中间结果；images 是 {图片相对路径: 图片二进制数据} 的字典
    middle_json, images = materialize_middle(result.middle_json)

    # 根据 PDF 文件名（不含扩展名）生成输出目录，例如 output/扫描件_检索增强生成综述
    document_dir = output_dir / file_path.stem

    # 遍历每一张图片，把它写到磁盘上
    for image_path, image_data in images.items():
        # 把图片路径转成 POSIX 风格（统一用 /），便于跨平台处理
        relative_path = PurePosixPath(image_path)

        # 安全校验：拒绝绝对路径和含 ".." 的路径，防止写到输出目录之外（路径穿越）
        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise ValueError("MinerU 返回了不安全的图片路径：{}".format(image_path))

        # 拼接最终保存路径：document_dir / 图片相对路径的各个部分
        target = document_dir.joinpath(*relative_path.parts)

        # 确保目标文件的父目录存在（不存在就递归创建），否则写文件会失败
        target.parent.mkdir(parents=True, exist_ok=True)

        # 把图片二进制数据写入目标文件
        target.write_bytes(image_data)

    # 用处理后的 middle_json 重新构造 ParseResult，并生成 Markdown 文本：
    # asset_base_url=file_path.stem 让 Markdown 里的图片链接以“文档目录名”为相对基路径，
    # 避免绝对路径或中文空格被 URL 编码成乱码
    return ParseResult(middle_json).markdown(asset_base_url=file_path.stem)

def main():
    # 批量测试 datas 目录下的复杂 PDF 文件
    for file_path in DATA_DIR.rglob("扫描件_检索增强生成综述.pdf"):
        text = parse_pdf(file_path)
        print("解析出的文本的内容:", text)
        print("MinerU 解析完成：{}，共 {} 个字符".format(file_path.name, len(text)))


if __name__ == "__main__":
    for file_path in DATA_DIR.rglob("扫描件_检索增强生成综述.pdf"):
        print("找到文件:", file_path, flush=True)
        text = parse_pdf(file_path)
        print("文本长度:", len(text), flush=True)
        print("文本前500字:", text[:500], flush=True)
        print("MinerU 解析完成：{}，共 {} 个字符".format(file_path.name, len(text)), flush=True)
