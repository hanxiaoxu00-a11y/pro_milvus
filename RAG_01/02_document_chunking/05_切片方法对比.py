# =============================================================================
# 05_chunking_comparison — 切片方法对比
# =============================================================================
# 用途：对比四种文档切片方法的效果，帮助学生选择合适的方法
# 难度：⭐⭐（2 星）
# =============================================================================
# 核心概念：
#   - 固定规则切片：简单快速，可能切断语义
#   - 滑动窗口切片：保持上下文连续性，有数据冗余
#   - AI 辅助切片：语义完整，需要 API 调用
#   - 概要生成切片：检索精准，额外生成成本
#
# 对比维度：切片质量、处理速度、存储成本、检索效果、实现复杂度
# =============================================================================

import re
import statistics
from dotenv import load_dotenv
load_dotenv()


# =============================================================================
# 四种切片方法
# =============================================================================

def fixed_chunking(text, chunk_size=100):
    """固定字符切片"""
    chunks = []
    for i in range(0, len(text), chunk_size):
        chunks.append(text[i:i + chunk_size])
    return chunks


def sliding_window_chunking(text, window_size=100, step_size=50):
    """滑动窗口切片"""
    chunks = []
    start = 0
    while start < len(text):
        chunk = text[start:start + window_size]
        chunks.append(chunk)
        start += step_size
        if start >= len(text):
            break
    return chunks


def ai_chunking(text, max_chunk_size=150):
    """模拟 AI 切片（按段落）"""
    paragraphs = re.split(r'\n\s*\n', text)
    chunks = [p.strip() for p in paragraphs if p.strip()]
    return chunks


def summary_chunking(text):
    """模拟概要切片（返回原文 + 摘要）"""
    paragraphs = re.split(r'\n\s*\n', text)
    chunks = []
    summaries = []
    for p in paragraphs:
        p = p.strip()
        if p:
            chunks.append(p)
            first_sentence = re.split(r'[.!?!.!?。！？]+', p)[0]
            summaries.append(
                first_sentence[:30] + "..."
                if len(first_sentence) > 30
                else first_sentence
            )
    return chunks, summaries


# =============================================================================
# 质量评估与检索模拟
# =============================================================================

def evaluate_chunk_quality(chunks):
    """评估切片质量的简单指标

    指标包括：
    - 平均长度
    - 长度标准差（越小说明越均匀）
    - 完整性评分（基于是否有完整句子）
    """
    if not chunks:
        return None

    lengths = [len(c) for c in chunks]
    avg_length = statistics.mean(lengths)
    std_length = statistics.stdev(lengths) if len(lengths) > 1 else 0
    complete_ratio = sum(1 for c in chunks if '。' in c or '.' in c) / len(chunks)

    return {
        "avg_length": avg_length,
        "std_length": std_length,
        "complete_ratio": complete_ratio,
        "total_chunks": len(chunks),
    }


def simulate_search(query, chunks):
    """模拟检索：基于关键词重叠度"""
    query_words = set(query.lower())
    scores = []
    for i, chunk in enumerate(chunks):
        chunk_words = set(chunk.lower())
        overlap = len(query_words & chunk_words)
        scores.append((i, overlap, chunk))
    scores.sort(key=lambda x: x[1], reverse=True)
    return scores[:3]


# =============================================================================
# 演示函数
# =============================================================================

def demo_all_methods():
    """演示四种切片方法"""
    print(f"\n-- 示例 1: 四种切片方法对比")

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

    print(f"原始文本长度：{len(text)} 字符\n")
    print(f"原始文本:\n{text[:200]}...\n")

    fixed = fixed_chunking(text, chunk_size=100)
    print(f"\n1. 固定字符切片 (chunk_size=100)")
    print(f"   切片数量：{len(fixed)}")
    for i, chunk in enumerate(fixed[:4]):
        print(f"   [{i+1}] {len(chunk)}字：{chunk[:40]}...")

    sliding = sliding_window_chunking(text, window_size=100, step_size=50)
    print(f"\n2. 滑动窗口切片 (window=100, step=50)")
    print(f"   切片数量：{len(sliding)}")
    for i, chunk in enumerate(sliding[:4]):
        print(f"   [{i+1}] {len(chunk)}字：{chunk[:40]}...")

    ai = ai_chunking(text, max_chunk_size=150)
    print(f"\n3. AI 辅助切片 (按段落)")
    print(f"   切片数量：{len(ai)}")
    for i, chunk in enumerate(ai[:4]):
        print(f"   [{i+1}] {len(chunk)}字：{chunk[:40]}...")

    summary_chunks, summary_list = summary_chunking(text)
    print(f"\n4. 概要生成切片")
    print(f"   切片数量：{len(summary_chunks)}")
    for i, (chunk, summ) in enumerate(zip(summary_chunks[:4], summary_list[:4])):
        print(f"   [{i+1}] 摘要：{summ}")


def demo_quality_evaluation():
    """演示切片质量评估"""
    print(f"\n-- 示例 2: 切片质量评估")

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

    methods = {
        "固定字符 (100)": fixed_chunking(text, 100),
        "固定字符 (150)": fixed_chunking(text, 150),
        "滑动窗口 (100/50)": sliding_window_chunking(text, 100, 50),
        "AI 辅助 (段落)": ai_chunking(text),
    }

    print(f"文本长度：{len(text)} 字符\n")
    print("质量评估结果:\n")

    results = []
    for name, chunks in methods.items():
        metrics = evaluate_chunk_quality(chunks)
        results.append((name, metrics))
        print(f"【{name}】")
        print(f"  切片数：{metrics['total_chunks']}")
        print(f"  平均长度：{metrics['avg_length']:.1f} 字")
        print(f"  长度波动：{metrics['std_length']:.1f} (越小越均匀)")
        print(f"  完整句比例：{metrics['complete_ratio']*100:.0f}%")
        print()

    best = max(results, key=lambda x: x[1]['complete_ratio'])
    print(f"推荐：语义完整性最佳 → {best[0]}")


def demo_search_comparison():
    """演示检索效果对比"""
    print(f"\n-- 示例 3: 检索效果模拟对比")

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

    fixed_chunks = fixed_chunking(text, 100)
    sliding_chunks = sliding_window_chunking(text, 100, 50)
    ai_chunks = ai_chunking(text)

    queries = [
        "滕王阁序的作者是谁？",
        "滕王阁序中提到的地理环境有哪些？",
        "滕王阁序表达了什么样的情感？",
    ]

    for query in queries:
        print(f"\n查询：{query}")
        print("-" * 50)

        for method_name, chunks in [
            ("固定字符", fixed_chunks),
            ("滑动窗口", sliding_chunks),
            ("AI 辅助", ai_chunks),
        ]:
            results = simulate_search(query, chunks)
            top_score = results[0][1] if results else 0
            print(f"  {method_name}: 最高匹配度={top_score}")
        print()


def demo_file_comparison():
    """演示文件切片对比"""
    print(f"\n-- 示例 4: 文件切片对比")

    import os
    file_path = os.path.join(os.path.dirname(__file__), "..", "data", "txt", "milvus_intro.txt")

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
    except FileNotFoundError:
        print(f"文件不存在：{file_path}")
        return

    print(f"文件：milvus_intro.txt")
    print(f"文本长度：{len(text)} 字符\n")

    methods = {
        "固定字符 (200)": fixed_chunking(text, 200),
        "滑动窗口 (200/100)": sliding_window_chunking(text, 200, 100),
        "AI 辅助 (段落)": ai_chunking(text),
    }

    print("切片结果对比：\n")
    for name, chunks in methods.items():
        print(f"【{name}】")
        print(f"  切片数量：{len(chunks)}")
        print(f"  平均长度：{sum(len(c) for c in chunks)/len(chunks):.1f} 字")
        print(f"  预览：")
        for i, chunk in enumerate(chunks[:2]):
            preview = chunk[:50].replace('\n', ' ')
            print(f"    [{i+1}] {preview}...")
        print()


def comprehensive_comparison_table():
    """打印综合对比表"""
    print(f"\n-- 示例 5: 综合评分表")

    print("""
┌────────────────────────────────────────────────────────────────────┐
│ 四种切片方法综合对比                                                │
├─────────────────┬──────────┬──────────┬──────────┬─────────────────┤
│      维度        │ 固定规则  │ 滑动窗口  │  AI 辅助   │   概要生成       │
├─────────────────┼──────────┼──────────┼──────────┼─────────────────┤
│ 实现难度        │  ⭐        │  ⭐⭐       │  ⭐⭐⭐      │   ⭐⭐⭐          │
│ 处理速度        │  ⭐⭐⭐⭐     │  ⭐⭐⭐      │  ⭐⭐       │   ⭐⭐           │
│ 语义完整性      │  ⭐⭐       │  ⭐⭐⭐      │  ⭐⭐⭐⭐     │   ⭐⭐⭐⭐         │
│ 检索精度        │  ⭐⭐       │  ⭐⭐⭐      │  ⭐⭐⭐⭐     │   ⭐⭐⭐⭐⭐        │
│ 存储成本        │  ⭐⭐⭐⭐     │  ⭐⭐⭐      │  ⭐⭐⭐⭐     │   ⭐⭐           │
│ 适用文档        │ 任意       │ 任意      │ 结构化    │ 长文档          │
│ 成本            │  无        │  无        │  API 费用   │   API 费用        │
└─────────────────┴──────────┴──────────┴──────────┴─────────────────┘

场景推荐:
  - 快速原型 → 固定规则（实现最快）
  - 生产环境 → 滑动窗口（通用首选）
  - 高质量 RAG → AI 辅助 + 概要
  - 成本敏感 → 滑动窗口（无需 API） ->  langchain 的递归切片方法
  - 实时处理 → 固定规则/滑动窗口
""")


def chunking_selection_guide():
    """打印切片方法选择指南"""
    print(f"\n-- 示例 6: 切片方法选择指南")

    print("""
如何选择切片方法？

Q1: 有 Token 预算吗？
├─ 没有 → 滑动窗口（推荐默认）
└─ 有 → Q2

Q2: 文档平均长度？
├─ <500 字 → AI 辅助切片（按语义分）
└─ >500 字 → Q3

Q3: 检索精度要求？
├─ 高 → 概要生成切片（摘 + 原文混合检索）
└─ 中 → AI 辅助切片

推荐配置:
1. 通用配置：滑动窗口，window=500, step=250
2. 高质量配置：AI 辅助 + 概要生成
3. 快速原型配置：固定字符，chunk_size=300
4. 长文档配置：概要生成 + 混合检索
""")


if __name__ == '__main__':
    print("\n" + "=" * 70)
    print("  切片方法对比（Chunking Comparison）")
    print("=" * 70 + "\n")

    demo_all_methods()
    demo_quality_evaluation()
    demo_search_comparison()
    demo_file_comparison()
    comprehensive_comparison_table()
    chunking_selection_guide()

    print("\n" + "=" * 70)
    print("  四种切片方法各有优劣，根据场景选择最合适的")
    print("  下一步：03_retrieval_methods/（检索方法）")
    print("=" * 70 + "\n")
