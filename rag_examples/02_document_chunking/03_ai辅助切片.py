# =============================================================================
# 03_ai_chunking — AI 辅助切片
# =============================================================================
# 用途：学习使用 AI（大语言模型）按语义边界智能切片
# 难度：⭐⭐⭐（3 星）
# =============================================================================
# 核心概念：
#   - 利用 AI 识别语义边界，按主题/内容自然分段
#   - 切片质量最高，但需要 API 调用
# 工作原理：
#   1. 将文档发送给 LLM
#   2. LLM 分析内容，识别主题/语义边界
#   3. LLM 返回建议的切分点
#   4. 按切分点分割文档
# =============================================================================

import os
import re
import json
from dotenv import load_dotenv
load_dotenv()     # 从 .env 文件加载环境变量（如 DASHSCOPE_API_KEY）


def ai_chunking_with_llm(text, max_chunks=5, api_key=None):
    """
    使用阿里云百炼 DashScope API 进行语义切片

    参数:
        text: 输入文本
        max_chunks: 期望的最大切片数
        api_key: API Key，默认从环境变量读取
    返回:
        切片列表
    """
    from openai import OpenAI

    if api_key is None:
        api_key = os.getenv("DASHSCOPE_API_KEY") or os.getenv("ALIYUN_API_KEY")
        # print(api_key)
        if not api_key:
            raise ValueError("未找到 API Key，请设置环境变量 DASHSCOPE_API_KEY 或 ALIYUN_API_KEY")

    client = OpenAI(
        api_key=api_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )

    # 让 LLM 返回“切分点字符索引”的 JSON
    # 注意：f-string 里想输出字面量 { } 要写成 {{ }}，所以下面是 {{{{ ... }}}}
    prompt = f"""请分析以下文本，找出{max_chunks}个语义边界（最适合切分的位置）。

                文本：
                {text}

                请按以下 JSON 格式返回切分点（每个切分点是文本中的起始索引位置）：
                {{{{
                    "split_points": [位置 1, 位置 2, ...],
                    "reasons": ["为什么在这里切分的原因 1", "原因 2", ...]
                }}}}

                注意：
                1. 切分点应该是段落或主题的边界
                2. 保持每个切片的语义完整性
                3. 返回纯 JSON，不要其他解释
                4. 第一个切分点应该是 0
                """

    print(f"\n调用模型：qwen-plus")
    print(f"文本长度：{len(text)} 字符")
    print("-" * 40)

    try:
        completion = client.chat.completions.create(
            model="qwen-plus",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt},
            ]
        )

        response_text = completion.choices[0].message.content
        print(f"API 响应原始内容:\n{response_text[:300]}...")

        # 清理可能的 markdown 标记
        # 对于大模型的返回内容，可能包含 markdown 格式，需要清理
        # （LLM 常把 JSON 包在 ```json ... ``` 里，直接 json.loads 会报错）
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()

        # 解析 LLM 返回的 JSON
        response = json.loads(response_text)
        split_points = response.get("split_points", [])   # 切分点（字符索引）
        reasons = response.get("reasons", [])             # 切分理由（仅展示用）

        print(f"\nLLM 返回的切分点: {split_points}")
        print(f"切分原因: {reasons[:3]}...")

        # 按切分点分割文本
        chunks = []
        if split_points:
            # 保险起见：如果第一个切分点不是 0，补上 0，避免开头内容丢失
            if split_points[0] != 0:
                split_points.insert(0, 0)

            # 相邻两个切分点之间就是一片：text[start] 到 text[end]
            for i, start in enumerate(split_points):
                end = split_points[i + 1] if i + 1 < len(split_points) else len(text)  # 最后一片切到文末
                chunk = text[start:end].strip()
                if chunk:  # 过滤空切片
                    chunks.append(chunk)
        else:
            # LLM 没给出切分点时，降级为按段落（空行）切
            print("  警告：API 未返回有效切分点，退化为按段落分割")
            paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
            chunks = paragraphs

        print(f"生成的切片数量：{len(chunks)}")
        return chunks

    except Exception as e:
        # 任何异常（网络/Key/JSON 解析失败）都降级为按段落分割，保证程序不中断
        print(f"API 调用失败：{e}")
        print("退化为按段落分割...")
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        return paragraphs


def sentence_clustering_chunking(text, sentences_per_chunk=3):
    """
    基于句子聚类的切片

    简化版"智能"切片：
    1. 先分割成句子
    2. 将相近的句子聚在一起
    3. 形成语义连贯的切片

    参数:
        text: 输入文本
        sentences_per_chunk: 每个切片的句子数
    返回:
        切片列表
    """
    sentences = re.split(r'[.!?!.!?。！？]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]

    if not sentences:
        return []

    # 每 sentences_per_chunk 句拼成一片
    chunks = []
    for i in range(0, len(sentences), sentences_per_chunk):
        group = sentences[i:i + sentences_per_chunk]
        chunk = "。".join(group) + "。"
        chunks.append(chunk)

    return chunks



def demo_real_ai_chunking():
    """演示真实 AI 切片（使用阿里云百炼 API）"""
    print(f"\n-- 示例 2: 真实 AI 切片（阿里云百炼 API）")

    text = """滕王阁序
唐·王勃
豫章故郡，洪都新府。星分翼轸，地接衡庐。襟三江而带五湖，控蛮荆而引瓯越。物华天宝，龙光射牛斗之墟；人杰地灵，徐孺下陈蕃之榻。雄州雾列，俊采星驰。台隍枕夷夏之交，宾主尽东南之美。都督阎公之雅望，棨戟遥临；宇文新州之懿范，襜帷暂驻。十旬休假，胜友如云；千里逢迎，高朋满座。腾蛟起凤，孟学士之词宗；紫电青霜，王将军之武库。家君作宰，路出名区；童子何知，躬逢胜饯。
时维九月，序属三秋。潦水尽而寒潭清，烟光凝而暮山紫。俨骖騑于上路，访风景于崇阿；临帝子之长洲，得天人之旧馆。层峦耸翠，上出重霄；飞阁流丹，下临无地。鹤汀凫渚，穷岛屿之萦回；桂殿兰宫，即冈峦之体势。
披绣闼，俯雕甍，山原旷其盈视，川泽纡其骇瞩。闾阎扑地，钟鸣鼎食之家；舸舰弥津，青雀黄龙之舳。云销雨霁，彩彻区明。落霞与孤鹜齐飞，秋水共长天一色。渔舟唱晚，响穷彭蠡之滨；雁阵惊寒，声断衡阳之浦。
遥襟甫畅，逸兴遄飞。爽籁发而清风生，纤歌凝而白云遏。睢园绿竹，气凌彭泽之樽；邺水朱华，光照临川之笔。四美具，二难并。穷睇眄于中天，极娱游于暇日。天高地迥，觉宇宙之无穷；兴尽悲来，识盈虚之有数。望长安于日下，目吴会于云间。地势极而南溟深，天柱高而北辰远。关山难越，谁悲失路之人？萍水相逢，尽是他乡之客。怀帝阍而不见，奉宣室以何年？
嗟乎！时运不齐，命途多舛。冯唐易老，李广难封。屈贾谊于长沙，非无圣主；窜梁鸿于海曲，岂乏明时？所赖君子见机，达人知命。老当益壮，宁移白首之心？穷且益坚，不坠青云之志。酌贪泉而觉爽，处涸辙以犹欢。北海虽赊，扶摇可接；东隅已逝，桑榆非晚。孟尝高洁，空余报国之情；阮籍猖狂，岂效穷途之哭！
勃，三尺微命，一介书生。无路请缨，等终军之弱冠；有怀投笔，慕宗悫之长风。舍簪笏于百龄，奉晨昏于万里。非谢家之宝树，接孟氏之芳邻。他日趋庭，叨陪鲤对；今兹捧袂，喜托龙门。杨意不逢，抚凌云而自惜；钟期既遇，奏流水以何惭？
呜乎！胜地不常，盛筵难再；兰亭已矣，梓泽丘墟。临别赠言，幸承恩于伟饯；登高作赋，是所望于群公。敢竭鄙怀，恭疏短引；一言均赋，四韵俱成。请洒潘江，各倾陆海云尔：
滕王高阁临江渚，佩玉鸣鸾罢歌舞。
画栋朝飞南浦云，珠帘暮卷西山雨。
闲云潭影日悠悠，物换星移几度秋。
阁中帝子今何在？槛外长江空自流。"""

    print(f"测试文本长度：{len(text)} 字符")
    print(f"期望切片数：3\n")

    chunks = ai_chunking_with_llm(text, max_chunks=3)

    print("\n切片结果预览：")
    for i, chunk in enumerate(chunks):
        print(f"\n【切片 {i+1}】({len(chunk)} 字符)")
        print(f"  内容：{chunk[:80]}...")


def demo_langchain_splitter():
    """演示 LangChain 文本分割器
        包含按字符、按递归规则、按 token、按 Markdown 标题、
            按代码语法、按语义聚类等"""
    print(f"\n-- 示例 4: LangChain 文本分割器")

    try:
        # 1. 导入两个切割工具  两种切法
        from langchain_text_splitters import (
            CharacterTextSplitter,
            RecursiveCharacterTextSplitter,
        )

        text = """滕王阁序
唐·王勃
豫章故郡，洪都新府。星分翼轸，地接衡庐。襟三江而带五湖，控蛮荆而引瓯越。物华天宝，龙光射牛斗之墟；人杰地灵，徐孺下陈蕃之榻。雄州雾列，俊采星驰。台隍枕夷夏之交，宾主尽东南之美。都督阎公之雅望，棨戟遥临；宇文新州之懿范，襜帷暂驻。十旬休假，胜友如云；千里逢迎，高朋满座。腾蛟起凤，孟学士之词宗；紫电青霜，王将军之武库。家君作宰，路出名区；童子何知，躬逢胜饯。
时维九月，序属三秋。潦水尽而寒潭清，烟光凝而暮山紫。俨骖騑于上路，访风景于崇阿；临帝子之长洲，得天人之旧馆。层峦耸翠，上出重霄；飞阁流丹，下临无地。鹤汀凫渚，穷岛屿之萦回；桂殿兰宫，即冈峦之体势。
披绣闼，俯雕甍，山原旷其盈视，川泽纡其骇瞩。闾阎扑地，钟鸣鼎食之家；舸舰弥津，青雀黄龙之舳。云销雨霁，彩彻区明。落霞与孤鹜齐飞，秋水共长天一色。渔舟唱晚，响穷彭蠡之滨；雁阵惊寒，声断衡阳之浦。
遥襟甫畅，逸兴遄飞。爽籁发而清风生，纤歌凝而白云遏。睢园绿竹，气凌彭泽之樽；邺水朱华，光照临川之笔。四美具，二难并。穷睇眄于中天，极娱游于暇日。天高地迥，觉宇宙之无穷；兴尽悲来，识盈虚之有数。望长安于日下，目吴会于云间。地势极而南溟深，天柱高而北辰远。关山难越，谁悲失路之人？萍水相逢，尽是他乡之客。怀帝阍而不见，奉宣室以何年？
嗟乎！时运不齐，命途多舛。冯唐易老，李广难封。屈贾谊于长沙，非无圣主；窜梁鸿于海曲，岂乏明时？所赖君子见机，达人知命。老当益壮，宁移白首之心？穷且益坚，不坠青云之志。酌贪泉而觉爽，处涸辙以犹欢。北海虽赊，扶摇可接；东隅已逝，桑榆非晚。孟尝高洁，空余报国之情；阮籍猖狂，岂效穷途之哭！
勃，三尺微命，一介书生。无路请缨，等终军之弱冠；有怀投笔，慕宗悫之长风。舍簪笏于百龄，奉晨昏于万里。非谢家之宝树，接孟氏之芳邻。他日趋庭，叨陪鲤对；今兹捧袂，喜托龙门。杨意不逢，抚凌云而自惜；钟期既遇，奏流水以何惭？
呜乎！胜地不常，盛筵难再；兰亭已矣，梓泽丘墟。临别赠言，幸承恩于伟饯；登高作赋，是所望于群公。敢竭鄙怀，恭疏短引；一言均赋，四韵俱成。请洒潘江，各倾陆海云尔：
滕王高阁临江渚，佩玉鸣鸾罢歌舞。
画栋朝飞南浦云，珠帘暮卷西山雨。
闲云潭影日悠悠，物换星移几度秋。
阁中帝子今何在？槛外长江空自流。"""

        print("1. CharacterTextSplitter（字符分割器）")
        print("-" * 40)

        # 只认换行符\n
        char_splitter = CharacterTextSplitter(
            separator="\n",
            chunk_size=100,
            chunk_overlap=20,
            length_function=len
        )

        char_chunks = char_splitter.split_text(text)
        print(f"切片数量：{len(char_chunks)}")
        for i, chunk in enumerate(char_chunks[:3]):
            print(f"  [{i+1}] {chunk[:50]}...")

        print()
        # 按优先级依次尝试
        print("2. RecursiveCharacterTextSplitter（递归字符分割器）")
        print("-" * 40)

        # 按分隔符列表从粗到细依次尝试：先按空行，再按换行，再按句号……
        # 这样能尽量在语义边界处断开，是 RAG 里最常用的切片器
        recursive_splitter = RecursiveCharacterTextSplitter(
            separators=["\n\n", "\n", "。", ".", " "],
            chunk_size=100,
            chunk_overlap=20,
            length_function=len
        )

        recursive_chunks = recursive_splitter.split_text(text)
        print(f"切片数量：{len(recursive_chunks)}")
        for i, chunk in enumerate(recursive_chunks[:3]):
            print(f"  [{i+1}] {chunk[:50]}...")

    except ImportError as e:
        print(f"需要安装：pip install langchain-text-splitters")
        print(f"错误：{e}")


def ai_chunking_best_practices():
    """AI 切片的最佳实践建议"""
    print(f"\n-- 示例 6: AI 切片最佳实践")

    print("""
AI 辅助切片最佳实践

1. 选择合适的触发时机
   - 文档预处理时一次性切片（推荐）
   - 按需动态切片（灵活但慢）

2. 设计有效的 Prompt
   - 明确告知 AI 切片的用途（检索/问答）
   - 指定期望的切片数量和大小
   - 要求返回结构化格式（JSON）

3. 降低成本的方法
   - 先用规则粗切，再用 AI 精切
   - 对长文档分段处理
   - 使用本地模型（Ollama）

4. 质量保证
   - 检查切片是否为空
   - 验证切片大小是否合理
   - 人工抽检切片质量

推荐流程:

  原始文档
      |
  [预处理] 清理格式、统一编码
      |
  [粗切] 按段落/章节分割（规则方法）
      |
  [精切] 对每个粗切片段用 AI 识别语义边界
      |
  [后处理] 合并过小切片，过滤空切片
      |
  最终切片列表

成本对比:

| 方法      | 速度 | 成本 | 质量    | 推荐场景      |
|-----------|------|------|---------|---------------|
| 固定切片  | 快   | 无   | 一般    | 原型/测试     |
| 滑动窗口  | 中   | 无   | 良好    | 生产环境      |
| AI 切片   | 慢   | 有   | 优秀    | 高质量 RAG    |
| 混合方法  | 中   | 低   | 优秀    | 推荐          |
""")


# =============================================================================
# 主程序入口
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  AI 辅助切片（AI-Assisted Chunking）")
    print("=" * 60)

    demo_real_ai_chunking()

    # 示例 2 需要 API Key，如果不需要可以注释掉
    demo_real_ai_chunking()

    demo_langchain_splitter()