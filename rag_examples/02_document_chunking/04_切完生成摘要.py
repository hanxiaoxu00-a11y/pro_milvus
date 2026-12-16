# =============================================================================
# 04_summary_chunking — 概要生成切片
# =============================================================================
# 用途：学习为每个切片生成摘要，用摘要进行检索，原文用于回答
# 难度：⭐⭐⭐（3 星）
# =============================================================================
# 核心概念：
#   - 为文档切片生成摘要
#   - 用摘要进行检索，原文用于回答
#   - 适合长文档检索场景
# 工作流程：
#   1. 将文档切片
#   2. 为每个切片生成一句话摘要
#   3. 检索时：用问题匹配摘要
#   4. 回答时：将原文 + 问题交给 LLM
# =============================================================================

import os
import re
from dotenv import load_dotenv
load_dotenv()      # 从 .env 文件加载环境变量（如 DASHSCOPE_API_KEY）


# 给一个文本切片生成一句话摘要。
def generate_summary_with_llm(chunk, summary_length=50, api_key=None):
    """
    使用阿里云百炼 DashScope API 生成摘要

    参数:
        chunk: 输入切片
        summary_length: 摘要最大长度
        api_key: API Key
    返回:
        摘要字符串
    """
    from openai import OpenAI

    if api_key is None:
        api_key = os.getenv("DASHSCOPE_API_KEY") or os.getenv("ALIYUN_API_KEY")
        if not api_key:
            raise ValueError("未找到 API Key，请设置环境变量 DASHSCOPE_API_KEY 或 ALIYUN_API_KEY")

    client = OpenAI(
        api_key=api_key,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )

    prompt = f"""请为以下文本生成一个简短的摘要（{summary_length}字以内）：

{chunk}

摘要要求：
1. 概括核心内容
2. 保持语义完整
3. 适合用于检索匹配
4. 直接返回摘要内容，不要其他解释

摘要："""

    print(f"调用模型：qwen-plus")
    print(f"原文长度：{len(chunk)} 字符")
    print(f"摘要长度限制：{summary_length} 字")
    print("-" * 40)

    try:
        # 调 qwen-plus 生成摘要，取第一条回复并 strip()。
        completion = client.chat.completions.create(
            model="qwen-plus",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt},
            ]
        )

        summary = completion.choices[0].message.content.strip()
        if summary.startswith('"') and summary.endswith('"'):
            summary = summary[1:-1]

        print(f"生成的摘要: {summary}")
        print("-" * 40)

        return summary

    except Exception as e:
        print(f"API 调用失败：{e}")
        print("退化为模拟摘要生成...")

def search_by_summary(query, chunks, summaries, top_k=2):
    """
    基于摘要的检索

    用问题匹配摘要，返回最相关的原文切片

    参数:
        query: 查询问题
        chunks: 原文切片列表
        summaries: 摘要列表
        top_k: 返回最相关的 k 个结果
    返回:
        (relevant_chunks, relevant_summaries, scores) 元组
    """
    # 极简的"字重叠"打分：把 query 拆成字符集合
    # 注意：中文按字算，细粒度但精度有限，教学演示够用
    query_words = set(query.lower())

    scores = []
    # 每个摘要和 query 比“重合字符数”，重合越多分越高。
    # 一个字符重合 分数就是1,是重合字符的个数
    for i, summary in enumerate(summaries):
        summary_words = set(summary.lower())
        overlap = len(query_words & summary_words)  # 交集大小 = 重合字符数
        scores.append((i, overlap))

    scores.sort(key=lambda x: x[1], reverse=True)  # 按分数降序
    top_indices = [idx for idx, score in scores[:top_k]]  # 取前 top_k 的索引

    relevant_chunks = [chunks[i] for i in top_indices]  # 返回原文
    relevant_summaries = [summaries[i] for i in top_indices]  # 返回摘要
    top_scores = [score for _, score in scores[:top_k]]  # 返回分数

    return relevant_chunks, relevant_summaries, top_scores


def rag_with_summary_retrieval(query, chunks, summaries, use_llm=False, api_key=None):
    """
    使用摘要检索的 RAG 流程

    1. 用问题匹配摘要
    2. 获取相关原文
    3. 生成回答（可调用真实 LLM）

    参数:
        query: 用户问题
        chunks: 原文切片列表
        summaries: 摘要列表
        use_llm: 是否使用真实 LLM 生成回答
        api_key: API Key
    返回:
        (answer, relevant_chunks, scores) 元组
    """
    if api_key is None:
        api_key = os.getenv("DASHSCOPE_API_KEY") or os.getenv("ALIYUN_API_KEY")

    # 1. 用问题匹配摘要
    relevant_chunks, relevant_summaries, scores = search_by_summary(
        query, chunks, summaries, top_k=2
    )

    context = "\n".join(relevant_chunks)

    if use_llm and api_key:
        from openai import OpenAI

        client = OpenAI(
            api_key=api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )

        prompt = f"""请根据以下相关信息回答问题。

相关信息：
{context}

用户问题：{query}

请基于上述信息给出准确、简洁的回答："""

        try:
            completion = client.chat.completions.create(
                model="qwen-plus",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": prompt},
                ]
            )
            answer = completion.choices[0].message.content.strip()
        except Exception as e:
            answer = f"[LLM 调用失败：{e}]\n\n根据以下相关信息：\n\n{context}\n\n我的回答：这个问题需要基于上述信息进行分析...（模拟回答）"
    else:
        answer = f"""根据以下相关信息：

{context}

我的回答：这个问题需要基于上述信息进行分析...（模拟回答）"""

    return answer, relevant_chunks, scores


def hybrid_search_with_summary(query, chunks, summaries):
    """
    混合检索：同时使用摘要和原文

    结合两者的优势，提高召回质量

    参数:
        query: 查询问题
        chunks: 原文切片列表
        summaries: 摘要列表
    返回:
        带分数的排序结果列表 [(索引, 分数), ...]
    """
    query_words = set(query.lower())

    # 摘要检索分数
    summary_scores = []
    for i, summary in enumerate(summaries):
        overlap = len(query_words & set(summary.lower()))
        summary_scores.append(overlap)

    # 原文检索分数
    chunk_scores = []
    for i, chunk in enumerate(chunks):
        overlap = len(query_words & set(chunk.lower()))
        chunk_scores.append(overlap)

    # 加权融合（摘要权重 0.6，原文权重 0.4）
    combined_scores = [
        0.6 * s + 0.4 * c
        for s, c in zip(summary_scores, chunk_scores)
    ]

    indexed_scores = [(i, score) for i, score in enumerate(combined_scores)]
    indexed_scores.sort(key=lambda x: x[1], reverse=True)

    return indexed_scores


def demo_llm_summary():
    """演示 LLM 生成摘要（需要 API Key）"""
    print(f"\n-- 示例 2: LLM 生成摘要（阿里云百炼 API）")

    chunk = """滕王阁序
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

    print(f"原文:\n{chunk}\n")

    summary = generate_summary_with_llm(chunk, summary_length=40)
    print(f"\n最终摘要：{summary}")



def compare_summary_vs_direct_chunking():
    """摘要切片 vs 直接切片对比"""
    print(f"\n-- 示例 6: 摘要切片 vs 直接切片对比")

    print("""
摘要切片 vs 直接切片对比

直接切片检索：
  - 检索内容：切片原文
  - 优点：简单直接，无需额外处理
  - 缺点：长文本有噪声，匹配精度可能低
  - 适用：短文档（<500 字符）

摘要切片检索：
  - 检索内容：切片摘要
  - 优点：简洁精准，减少噪声干扰
  - 缺点：需要生成摘要，增加成本
  - 适用：长文档（>500 字符）

使用建议:

1. 文档较短（<500 字符）
   -> 直接用原文检索（简单高效）

2. 文档中等（500-2000 字符）
   -> 摘要 + 原文混合检索（平衡效果和成本）

3. 文档很长（>2000 字符）
   -> 用摘要检索（减少噪声）
""")


# =============================================================================
# 主程序入口
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  概要生成切片（Summary Chunking）")
    print("=" * 60)


    # 示例 2 需要 API Key，如果不需要可以注释掉
    demo_llm_summary()

    compare_summary_vs_direct_chunking()


    chunks = [
        "君不见黄河之水天上来，奔流到海不复回。君不见高堂明镜悲白发，朝如青丝暮成雪。人生得意须尽欢，莫使金樽空对月。天生我材必有用，千金散尽还复来。",
        "床前明月光，疑是地上霜。举头望明月，低头思故乡。",
        "花间一壶酒，独酌无相亲。举杯邀明月，对影成三人。月既不解饮，影徒随我身。暂伴月将影，行乐须及春。",
    ]

    summaries = [
        "《将进酒》节选，写人生短暂、及时行乐与自信豪迈。",
        "《静夜思》，写月夜思乡。",
        "《月下独酌》，写花间独饮、邀月对影的孤寂与浪漫。",
    ]

    query = "李白写月亮的诗"

    # search_by_summary 返回 (chunks, summaries, scores)
    r_chunks, r_summaries, r_scores = search_by_summary(query, chunks, summaries, top_k=2)
    print("\n-- search_by_summary --")
    print(r_chunks)
    print(r_summaries)
    print(r_scores)

    # rag_with_summary_retrieval 返回 (answer, chunks, scores)
    answer, _, _ = rag_with_summary_retrieval(query, chunks, summaries, use_llm=False)
    print("\n-- rag_with_summary_retrieval --")
    print(answer)

    # hybrid_search_with_summary 返回 [(索引, 分数), ...]
    ranked = hybrid_search_with_summary(query, chunks, summaries)
    print("\n-- hybrid_search_with_summary --")
    print(ranked)
