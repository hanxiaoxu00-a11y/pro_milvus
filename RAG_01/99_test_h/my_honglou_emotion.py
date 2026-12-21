# =============================================================================
# 红楼梦 — 情绪识别 + 免费人物表情图（MVP）
# =============================================================================
# 情绪来源（按优先级）：
#   1. 用户这句话明确表达“愤怒” → 人物图用“愤怒”
#   2. 人物回复里的说话 / 括号动作能识别出情绪 → 用人物情绪
#   3. 用户这句话能识别出其他情绪 → 用用户情绪
#   4. 都没有 → “平静”
#
# 生图：Pollinations Classic 免费接口（当前默认 Sana），不需要 API Key。
# 免费额度按 IP 限速，因此只在首次遇到“人物 + 情绪”时请求，成功后缓存到本地。
# 发送给外部生图服务的只有下面固定的人物外观、表情和画风提示词，
# 不发送聊天内容、历史记录、本地路径或密钥。
# =============================================================================

import logging
import math
import os
import re
import threading
import zlib
from urllib.parse import quote

import requests

logger = logging.getLogger(__name__)

PROMPT_VERSION = "v2"
IMAGE_WIDTH = 512
IMAGE_HEIGHT = 512
UPSTREAM_TIMEOUT = (10, 90)
MAX_IMAGE_BYTES = 8 * 1024 * 1024

# 默认直连，绕开本机失效的系统代理；如需走系统代理，设置环境变量为 0。
IMAGE_API_URL = os.environ.get(
    "HONGLOU_IMAGE_API_URL", "https://image.pollinations.ai/prompt"
).rstrip("/")
IMAGE_DIR = os.environ.get("HONGLOU_EMOTION_DIR") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "emotion_images"
)

EMOTION_PROMPTS = {
    "平静": "serene calm expression, relaxed eyebrows, soft closed-lip smile, tranquil eyes looking gently at viewer",
    "开心": "very happy joyful expression, big radiant smile showing teeth, eyes squeezed into happy crescents, laughing cheerfully",
    "愤怒": "unmistakable furious angry expression, EXTREME CLOSE-UP face, sharply knitted furrowed eyebrows, wide glaring eyes, nose scrunched, lips curled in a snarl showing clenched teeth, flushed cheeks, intense enraged stare directly at viewer",
    "悲伤": "unmistakable deeply grieved sad expression, crying openly, tears streaming down cheeks, eyebrows raised in grief, trembling downturned lips, heartbroken look",
    "惊讶": "unmistakable very surprised expression, eyes bulging wide, eyebrows shot high, jaw dropped, mouth open in a gasp",
    "害羞": "unmistakable very shy bashful expression, cheeks deeply flushed bright red, eyes lowered bashfully, biting lower lip, timid smile, head tilted down",
}

# 同一人物始终使用同一套外观描述和同一个 seed，尽量保持不同情绪下像同一个人。
ROLE_PROFILES = {
    "林黛玉": "a slender, fragile, poetic young Chinese noblewoman with a pale delicate oval face, long black hair in a loose low bun with a small jade hairpin, wearing layered pale ivory and soft blue-green Hanfu with a light embroidered shawl",
    "薛宝钗": "a graceful, poised young Chinese noblewoman with a gentle round face, fair skin, glossy black hair in a neat high bun with a golden hairpin, wearing warm apricot and cream Hanfu with a peony motif",
    "贾宝玉": "a handsome aristocratic young Chinese nobleman with a fair refined face, dark expressive eyes, long black hair tied with a red-gold crown ribbon, wearing a crimson and cream embroidered Hanfu robe and a jade pendant",
    "王熙凤": "a striking, confident young Chinese noblewoman with sharply arched eyebrows, bright phoenix eyes, black hair in an elaborate high bun with gold and pearl ornaments, wearing rich crimson and gold brocade Hanfu",
    "贾母": "a dignified elderly Chinese noblewoman with silver-white hair in an elegant bun with a jade hairpin, kind wrinkled face, wearing deep burgundy and gold embroidered Hanfu",
    "史湘云": "a lively, bright-eyed young Chinese noblewoman with a round face, black hair in a playful side bun with a ribbon, wearing lively coral-red and cream Hanfu",
    "晴雯": "a spirited, beautiful young Chinese maidservant with sharply defined eyebrows, bright eyes, black hair in two neat loops with a simple silver ornament, wearing rose-pink and white Hanfu",
    "袭人": "a gentle, graceful young Chinese maidservant with soft features, a mild expression, black hair in a simple neat bun with a pearl pin, wearing muted lilac and cream Hanfu",
    "探春": "an intelligent, heroic young Chinese noblewoman with clear bright eyes, black hair in a refined bun with a red tassel, wearing vivid rose-red and white Hanfu",
}

STYLE_PROMPT = (
    "Close-up head and shoulders portrait, face large and clearly visible, centered, "
    "traditional Chinese gongbi watercolor illustration, Dream of the Red Chamber, "
    "warm beige xuan paper background with a subtle plum blossom branch, soft diffused lighting, "
    "rich fabric details, elegant classic novel aesthetic, no text, no letters, no caption, no frame"
)

ROLE_SLUGS = {
    "林黛玉": "lin_daiyu",
    "薛宝钗": "xue_baochai",
    "贾宝玉": "jia_baoyu",
    "王熙凤": "wang_xifeng",
    "贾母": "jia_mu",
    "史湘云": "shi_xiangyun",
    "晴雯": "qing_wen",
    "袭人": "xi_ren",
    "探春": "tan_chun",
}
EMOTION_SLUGS = {
    "平静": "calm",
    "开心": "happy",
    "愤怒": "angry",
    "悲伤": "sad",
    "惊讶": "surprised",
    "害羞": "shy",
}
MIME_EXT = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}

# 关键词尽量用完整词组，避免把“冷笑”误判成开心；优先级用于同分时决定。
EMOTION_PRIORITY = ("愤怒", "悲伤", "惊讶", "害羞", "开心", "平静")
EMOTION_KEYWORDS = {
    "愤怒": (
        "愤怒", "生气", "发怒", "发火", "动怒", "大怒", "震怒", "恼怒", "气恼", "气愤",
        "愤恨", "恼火", "气急", "气冲冲", "怒气冲冲", "火冒三丈", "怒不可遏", "勃然大怒",
        "咬牙切齿", "怒目", "瞪眼", "拍案", "拍桌子", "厉声", "呵斥", "斥责", "冷笑",
        "讥笑", "嗤笑", "嘲讽", "冷嘲", "恨恨", "气死", "混蛋", "混账", "岂有此理",
        "放肆", "大胆", "滚出去", "恼羞成怒", "嗔怒", "嗔怪", "愠怒", "怒道", "喝道",
        "沉下脸", "脸色一沉", "拂袖", "摔门", "摔东西", "火气", "恼了",
    ),
    "开心": (
        "开心", "高兴", "欢喜", "喜悦", "快乐", "愉快", "欣喜", "兴奋", "乐了", "快活",
        "喜笑颜开", "眉开眼笑", "笑逐颜开", "笑容", "笑意", "笑脸", "微笑", "笑道",
        "笑了", "笑着", "大笑", "笑了起来", "咯咯笑", "抿嘴笑", "掩口笑", "嫣然一笑",
        "含笑道", "笑眯眯", "笑盈盈", "嘻嘻", "哈哈", "呵呵", "拍手笑", "喜不自胜",
        "喜出望外", "心花怒放", "兴高采烈", "眉飞色舞", "好开心", "太棒了", "太好了",
        "有趣", "好笑", "逗笑", "破涕为笑", "展颜", "轻笑", "莞尔", "抿嘴一笑",
    ),
    "悲伤": (
        "悲伤", "难过", "伤心", "悲痛", "悲哀", "忧伤", "忧郁", "伤感", "心酸", "辛酸",
        "凄凉", "悲痛欲绝", "泪流", "泪下", "流泪", "落泪", "眼泪", "哭了", "哭道",
        "哭着", "抽泣", "哽咽", "啜泣", "掩面而泣", "泪如雨下", "泣不成声", "肝肠寸断",
        "心如刀割", "痛心", "叹息", "长叹", "叹气", "黯然", "黯然神伤", "惆怅", "悲凉",
        "凄然", "伤心欲绝", "欲哭无泪", "鼻子一酸", "眼圈一红", "红了眼眶", "悲从中来",
        "愁苦", "哀愁", "哀伤", "哀叹", "含泪", "委屈", "无奈",
    ),
    "惊讶": (
        "惊讶", "吃惊", "惊愕", "惊诧", "惊奇", "诧异", "震惊", "惊呆", "愣住", "一愣",
        "愕然", "瞠目结舌", "目瞪口呆", "大吃一惊", "大惊", "难以置信", "不可思议",
        "想不到", "竟有此事", "啊呀", "哎呀", "天哪", "怎么会", "竟会", "居然", "竟然",
        "吓了一跳", "怔住", "呆住", "张大嘴", "睁大眼", "挑眉", "扬起眉", "扬起眉毛",
    ),
    "害羞": (
        "害羞", "羞涩", "羞怯", "娇羞", "羞红", "脸红", "红了脸", "涨红", "绯红",
        "不好意思", "难为情", "忸怩", "扭捏", "羞得", "低下头", "垂眸", "低头", "抿嘴",
        "含羞", "羞答答", "耳根红", "耳根发热", "脸颊发烫", "脸一红", "娇嗔", "嗔道",
        "羞赧", "赧然", "掩面", "不敢看", "躲闪", "别过脸", "垂首",
    ),
    "平静": (
        "平静", "淡定", "从容", "不慌不忙", "神色如常", "神色平静", "波澜不惊", "心平气和",
        "泰然", "淡然", "淡淡地", "淡淡道", "不急不缓", "若无其事", "云淡风轻", "平静地",
        "镇定", "冷静", "沉静", "安详", "慢条斯理", "不紧不慢",
    ),
}

# 匹配关键词前，检查前面是否紧跟否定词（如“不生气”“别发怒”）。
_NEGATION_PREFIX = (
    "并不|并未|毫不|不再|没有|不必|不用|不会|不太|不怎么|没那么|不是|不|没|别|莫|勿|并非"
)
_NEGATION_TAIL = r"(?:很|太|十分|非常|特别|那么|这么|再|要|会|敢|应该|值得|是|算|至于){0,2}$"
_NEGATION_RE = re.compile(r"(?:" + _NEGATION_PREFIX + r")" + _NEGATION_TAIL)


class ImageGenerationError(Exception):
    """免费生图服务失败；status_code 与 retry_after 供接口层返回给前端。"""

    def __init__(self, message, status_code=502, retry_after=None):
        super().__init__(message)
        self.status_code = status_code
        self.retry_after = retry_after


def _is_negated(text, start):
    prefix = text[max(0, start - 10):start]
    return bool(_NEGATION_RE.search(prefix))


def detect_emotions(text):
    """返回 {情绪: 命中次数}；只做关键词规则，适合 MVP。"""
    text = str(text or "")
    scores = {}
    for emotion, keywords in EMOTION_KEYWORDS.items():
        score = 0
        for keyword in keywords:
            pos = 0
            while True:
                found = text.find(keyword, pos)
                if found < 0:
                    break
                if not _is_negated(text, found):
                    score += 1
                pos = found + len(keyword)
        if score:
            scores[emotion] = score
    return scores


def _best_emotion(scores):
    best_emotion = None
    best_score = 0
    for emotion in EMOTION_PRIORITY:
        score = scores.get(emotion, 0)
        if score > best_score:
            best_emotion = emotion
            best_score = score
    return best_emotion


def _pick_role(messages, requested_role):
    if requested_role in ROLE_PROFILES:
        return requested_role
    for item in reversed(messages or []):
        if isinstance(item, dict) and item.get("speaker") in ROLE_PROFILES:
            return item["speaker"]
    return ""


def infer_emotion(user_text, messages, requested_role=""):
    """根据用户本句和人物回复，决定要展示的人物和情绪。"""
    role = _pick_role(messages, requested_role)
    assistant_text = "\n".join(
        str(item.get("text") or "")
        for item in (messages or [])
        if isinstance(item, dict)
    )
    user_scores = detect_emotions(user_text)
    assistant_scores = detect_emotions(assistant_text)

    # 用户明确表达愤怒时优先让人物图变愤怒，符合“我说愤怒，对面人物也愤怒”的需求。
    if user_scores.get("愤怒", 0) > 0:
        emotion, source = "愤怒", "user"
    else:
        assistant_emotion = _best_emotion(assistant_scores)
        if assistant_emotion:
            emotion, source = assistant_emotion, "assistant"
        else:
            user_emotion = _best_emotion(user_scores)
            if user_emotion:
                emotion, source = user_emotion, "user"
            else:
                emotion, source = "平静", "default"

    return {"role": role, "emotion": emotion, "source": source}


def _validate(role, emotion):
    if role not in ROLE_PROFILES:
        raise ValueError("不支持的人物")
    if emotion not in EMOTION_PROMPTS:
        raise ValueError("不支持的情绪")


def build_prompt(role, emotion):
    _validate(role, emotion)
    # 表情放在最前面，让免费模型优先画出明显的面部情绪。
    return f"{EMOTION_PROMPTS[emotion]}, {ROLE_PROFILES[role]}, {STYLE_PROMPT}"


def _seed_for(role):
    return zlib.crc32(("honglou-emotion-mvp-v1:" + role).encode("utf-8")) & 0x7FFFFFFF


def _cache_stem(role, emotion):
    return f"{PROMPT_VERSION}_{ROLE_SLUGS[role]}_{EMOTION_SLUGS[emotion]}"


def _detect_image_mime(data):
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _load_cached(role, emotion):
    stem = _cache_stem(role, emotion)
    for media_type, ext in MIME_EXT.items():
        path = os.path.join(IMAGE_DIR, stem + ext)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError:
            continue
        detected = _detect_image_mime(data)
        if detected:
            return {"data": data, "media_type": detected, "cache_hit": True}
    return None


def _parse_retry_after(value, default):
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        return default
    if seconds <= 0:
        return 1
    return max(1, min(120, int(math.ceil(seconds))))


def _bypass_proxy():
    value = os.environ.get("HONGLOU_IMAGE_BYPASS_PROXY", "1").strip().lower()
    return value not in {"0", "false", "no", "off"}


def _fetch_upstream(prompt, seed):
    url = IMAGE_API_URL + "/" + quote(prompt, safe="")
    params = {
        "width": IMAGE_WIDTH,
        "height": IMAGE_HEIGHT,
        "seed": seed,
        "nologo": "true",
    }
    session = requests.Session()
    # 本机 Windows 注册表中的代理会让 requests 报 SSL EOF；默认直连，可配置关闭。
    session.trust_env = not _bypass_proxy()
    try:
        try:
            resp = session.get(url, params=params, timeout=UPSTREAM_TIMEOUT)
        except requests.Timeout as exc:
            raise ImageGenerationError("生图服务响应超时，请稍后重试", 503, 3) from exc
        except requests.RequestException as exc:
            raise ImageGenerationError("暂时无法连接免费生图服务，请稍后重试", 502, 5) from exc

        if resp.status_code in (402, 429):
            wait = _parse_retry_after(resp.headers.get("Retry-After"), 45)
            logger.warning("Pollinations 免费额度限流：status=%s retry_after=%s", resp.status_code, wait)
            raise ImageGenerationError("免费生图额度正忙，稍后会自动重试", 429, wait)
        if resp.status_code == 503:
            wait = _parse_retry_after(resp.headers.get("Retry-After"), 3)
            raise ImageGenerationError("生图服务暂时繁忙，稍后会自动重试", 503, wait)
        if resp.status_code != 200:
            logger.warning("Pollinations 生图失败：status=%s", resp.status_code)
            raise ImageGenerationError("生图服务暂时不可用，请稍后重试", 502, 5)

        data = resp.content
        if len(data) > MAX_IMAGE_BYTES:
            raise ImageGenerationError("生图服务返回的图片过大", 502, 5)
        media_type = _detect_image_mime(data)
        if not media_type:
            raise ImageGenerationError("生图服务返回了无法识别的图片", 502, 5)
        return data, media_type
    finally:
        session.close()


# 免费接口同一时间只适合一个请求；串行化可避免同一人物、同一情绪的并发重复生成。
_GENERATE_LOCK = threading.Lock()


def get_emotion_image(role, emotion):
    """返回 {data, media_type, cache_hit}；先查缓存，没有才请求免费生图接口。"""
    _validate(role, emotion)
    cached = _load_cached(role, emotion)
    if cached:
        return cached

    with _GENERATE_LOCK:
        cached = _load_cached(role, emotion)
        if cached:
            return cached

        prompt = build_prompt(role, emotion)
        data, media_type = _fetch_upstream(prompt, _seed_for(role))

        tmp_path = None
        try:
            os.makedirs(IMAGE_DIR, exist_ok=True)
            final_path = os.path.join(IMAGE_DIR, _cache_stem(role, emotion) + MIME_EXT[media_type])
            tmp_path = final_path + ".part"
            with open(tmp_path, "wb") as f:
                f.write(data)
            os.replace(tmp_path, final_path)
        except OSError as exc:
            # 缓存失败不影响这一次展示；下次会重新请求。
            logger.warning("表情图缓存写入失败：%s", exc)
            if tmp_path:
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

        return {"data": data, "media_type": media_type, "cache_hit": False}
