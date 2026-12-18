# =============================================================================
# 02_sliding_window — 滑动窗口切片
# =============================================================================
# 用途：学习保持上下文连续性的切片方法 — 固定大小的窗口在文本上滑动
# 难度：⭐⭐（2 星）
# =============================================================================
# 核心概念：
#   - 固定大小的窗口滑动，每次移动一个步长
#   - 相邻切片有重叠，保持语义连续性
# 核心参数：
#   - window_size（窗口大小）：每个切片包含多少字符
#   - step_size（步长）：每次滑动多少字符
#   - overlap（重叠）：window_size - step_size
# =============================================================================

import re


# =============================================================================
# 核心切片函数
# =============================================================================

# 带重叠的固定切片和滑动窗口切片本质是同一个
def sliding_window_chunking(text, window_size=100, step_size=50):
    """
    基础滑动窗口切片

    参数:
        text: 输入文本
        window_size: 窗口大小（每个切片的字符数）
        step_size: 步长（每次滑动的字符数）
    返回:
        切片列表
    """
    chunks = []                         # ① 结果列表，存放所有切片
    start = 0                           # ② 窗口左边界，从 0 开始
    while start < len(text):            # ③ 只要还没滑到最后
        end = start + window_size       # ④ 窗口右边界 = 左边界 + 窗口大小
        chunk = text[start:end]         # ⑤ 切出这一片（Python 切片会自动截断超出的部分）
        chunks.append(chunk)            # ⑥ 加入结果
        start += step_size              # ⑦ 窗口右移一个步长（step < window 就产生了重叠）
        if end >= len(text):            # ⑧ 如果这一刀已经切到末尾
            break                       # 就结束，避免空转
    return chunks                       # ⑨ 返回所有切片


def sliding_window_by_words(text, window_words=15, step_words=8):
    """
    按单词的滑动窗口切片（适合英文）

    参数:
        text: 输入文本
        window_words: 窗口包含的单词数
        step_words: 滑动步长的单词数
    返回:
        切片列表
    """
    words = text.split()            # ① 按空白字符切成单词列表
    chunks = []                     # ② 结果列表
    start = 0                       # ③ 单词索引，从第 0 个开始
    while start < len(words):       # ④ 还没滑完所有单词
        end = min(start + window_words, len(words))  # ⑤ 右边界，但不能超过总词数   有min() 防止越界
        chunk = ' '.join(words[start:end])           # ⑥ 取出这一段的单词，用空格拼回文本
        chunks.append(chunk)        # ⑦ 存入结果
        start += step_words         # ⑧ 单词窗口右移 step_words 个
        if end >= len(words):       # ⑨ 已经到最后一个单词
            break                   # 结束
    return chunks                   # ⑩ 返回


def sliding_window_with_sentence_boundary(text, window_sentences=3, step_sentences=2):
    """
    滑动窗口 + 句子边界

    窗口按句子数量滑动，确保句子完整

    参数:
        text: 输入文本
        window_sentences: 窗口包含的句子数
        step_sentences: 滑动步长的句子数
    返回:
        切片列表
    """
    sentences = re.split(r'[.!?。！？]+', text)        # ① 按中英文标点切句（+表示连续标点算一个）
    sentences = [s.strip() for s in sentences if s.strip()]  # ② 去空格，删空句
    chunks = []                                              # ③ 结果列表
    start = 0                                                # ④ 句子索引
    while start < len(sentences):                            # ⑤ 还没滑完
        end = min(start + window_sentences, len(sentences))  # ⑥ 右边界不越界
        chunk = '。'.join(sentences[start:end]) + '。'        # ⑦ 把这几句拼起来，用句号连接并补结尾
        chunks.append(chunk)                                 # ⑧ 存结果
        start += step_sentences                              # ⑨ 句子窗口右移
        if end >= len(sentences):                            # ⑩ 到最后一句
            break                                            # 结束
    return chunks                                            # ⑪ 返回


def visualize_sliding_window(text, window_size=20, step_size=10, max_windows=5):
    """
    可视化滑动窗口过程

    参数:
        text: 输入文本
        window_size: 窗口大小
        step_size: 滑动步长
        max_windows: 最多显示的窗口数
    """
    print(f"文本长度：{len(text)}, 窗口：{window_size}, 步长：{step_size}")  # ① 打印参数
    start = 0                                       # ② 起点
    i = 1                                           # ③ 窗口编号，从 1 开始
    while start < len(text) and i <= max_windows:   # ④ 双重条件：没到末尾 且 没超过显示上限
        end = min(start + window_size, len(text))   # ⑤ 右边界不越界
        print(f"窗口{i}: {text[start:end]}")         # ⑥ 打印这一窗口的内容
        start += step_size                          # ⑦ 右移
        i += 1                                      # ⑧ 编号 +1


def compare_sliding_window_params(text):
    """
    对比不同滑动窗口参数的效果

    参数:
        text: 输入文本
    """
    print(f"\n-- 示例 5: 参数对比实验")

    params_list = [                # ① 三组要对比的参数
        (100, 80, "小重叠 (20%)"),  # window=100, step=80 → overlap=20
        (100, 50, "中重叠 (50%)"),  # window=100, step=50 → overlap=50
        (100, 20, "大重叠 (80%)"),  # window=100, step=20 → overlap=80
    ]

    print(f"文本长度：{len(text)} 字符")
    print(f"窗口大小：固定 100 字符")
    print(f"对比不同步长的效果\n")

    results = []

    for window_size, step_size, label in params_list:
        chunks = sliding_window_chunking(text, window_size, step_size)
        overlap = window_size - step_size
        overlap_ratio = overlap / window_size * 100

        results.append({
            "label": label,
            "window": window_size,
            "step": step_size,
            "overlap": overlap,
            "chunks": len(chunks)
        })

        print(f"{label}:")
        print(f"  步长={step_size}, 重叠={overlap} ({overlap_ratio:.0f}%)")
        print(f"  切片数量：{len(chunks)}")
        print(f"  总覆盖字符：{len(chunks) * window_size} (有重复)")
        print()

    print("选择建议：")
    print("  - 小重叠 (20%)：节省空间，适合粗略检索")
    print("  - 中重叠 (50%)：平衡性能和精度（推荐）")
    print("  - 大重叠 (80%)：保持上下文，适合精细检索")


def sliding_window_summary():
    """滑动窗口切片的优缺点总结"""
    print(f"\n-- 示例 6: 滑动窗口切片总结")

    print("""
滑动窗口切片 vs 固定切片

滑动窗口优势：
  - 保持上下文连续性
  - 减少语义切断的影响
  - 检索时召回更完整的信息

滑动窗口劣势：
  - 数据冗余（重叠部分重复存储）
  - 切片数量更多，存储成本增加
  - 检索时可能有重复结果

使用建议:

1. 文档较短（<1000 字符）
   -> 用小步长（step=window/4），保持完整上下文

2. 文档中等（1000-5000 字符）
   -> 用中等步长（step=window/2），平衡性能和精度

3. 文档很长（>5000 字符）
   -> 用大步长（step=window*3/4），减少冗余

参数建议:

| 场景    | 窗口大小 | 步长  | 重叠率 | 适用        |
|---------|----------|-------|--------|-------------|
| 短文档  | 200      | 100   | 50%    | 通用        |
| 中档文档 | 500      | 250   | 50%    | 通用        |
| 长文档  | 1000     | 500   | 50%    | 通用        |
| 高精度  | 300      | 75    | 75%    | 法律/医疗   |
| 省空间  | 500      | 400   | 20%    | 快速原型    |

注意事项:

1. 重叠率 = (window_size - step_size) / window_size
2. 重叠率越高，存储成本越大，但检索效果通常越好
3. 建议从 50% 重叠率开始，根据效果调整
""")


# =============================================================================
# 演示函数
# =============================================================================

def demo_basic_sliding_window():
    """演示基础滑动窗口"""
    print(f"\n-- 示例 1: 基础滑动窗口")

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
    chunks = sliding_window_chunking(text, window_size=30, step_size=10)
    print(f"切片数量：{len(chunks)}")
    for i, chunk in enumerate(chunks):
        print(f"切片 {i+1}: {chunk}")


def demo_visualize_window():
    """演示可视化滑动过程"""
    print(f"\n-- 示例 2: 可视化滑动过程")

    text = '''滕王阁序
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
    阁中帝子今何在？槛外长江空自流。'''
    visualize_sliding_window(text, window_size=18, step_size=10)


def demo_word_sliding_window():
    """演示按单词滑动窗口"""
    print(f"\n-- 示例 3: 按单词滑动窗口")

    text = """Machine learning is a subset of artificial intelligence.
It enables computers to learn from data without being explicitly programmed.
Deep learning uses neural networks with multiple layers.
Natural language processing helps computers understand human language.
Computer vision allows machines to interpret and analyze images."""

    print(f"原始文本单词数：{len(text.split())}")
    print(f"窗口大小：15 单词")
    print(f"步长：8 单词\n")

    chunks = sliding_window_by_words(text)
    print(f"切片数量：{len(chunks)}")
    for i, chunk in enumerate(chunks):
        print(f"切片{i+1}: {chunk}")


def demo_sentence_boundary_window():
    """演示句子边界滑动窗口"""
    print(f"\n-- 示例 4: 滑动窗口 + 句子边界")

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

    print(f"窗口大小：3 句子")
    print(f"步长：2 句子\n")

    chunks = sliding_window_with_sentence_boundary(text)

    print(f"切片数量：{len(chunks)}")
    for i, chunk in enumerate(chunks):
        print(f"切片{i+1}: {chunk}")


def demo_parameter_comparison():
    """运行参数对比实验"""
    text = """
    白日依山尽，黄河入海流。
    欲穷千里目，更上一层楼。
    """.strip() * 3

    compare_sliding_window_params(text)


# =============================================================================
# 主程序入口
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  滑动窗口切片（Sliding Window Chunking）")
    print("=" * 60)

    demo_basic_sliding_window()
    demo_visualize_window()
    demo_word_sliding_window()
    demo_sentence_boundary_window()
    demo_parameter_comparison()
    sliding_window_summary()
