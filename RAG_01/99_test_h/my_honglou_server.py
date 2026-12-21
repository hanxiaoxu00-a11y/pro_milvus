# =============================================================================
# 红楼梦 — 后端服务（FastAPI）
# =============================================================================

import os
import sys
import json
import logging
from contextlib import asynccontextmanager

from openai import OpenAI
import requests
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)

from my_honglou_milvus import ensure_data, load_collection, ask
from my_honglou_frontend import get_html
from my_honglou_emotion import infer_emotion, build_prompt

logger = logging.getLogger(__name__)


def _load_image_api_key():
    """读取火山方舟 DOUBAO_API_KEY；兼容别名 ARK_API_KEY。"""
    key = _setting("DOUBAO_API_KEY", "")
    if key:
        return key
    key = _setting("ARK_API_KEY", "")
    if key:
        return key
    return ""


def _setting(name, default):
    """读取指定非密钥配置，不输出 .env 内容。"""
    value = os.environ.get(name)
    if value is not None and value.strip():
        return value.strip()
    for env_path in (
        os.path.abspath(os.path.join(BASE_DIR, "..", "..", ".env")),
        os.path.join(BASE_DIR, ".env"),
        os.path.join(os.getcwd(), ".env"),
    ):
        try:
            with open(env_path, "r", encoding="utf-8-sig") as env_file:
                for line in env_file:
                    key, separator, configured = line.partition("=")
                    if separator and key.strip() == name:
                        return configured.strip().strip("\"'") or default
        except OSError:
            continue
    return default


def _image_size_setting():
    """Seedream API 使用 1K/2K/4K 规格名。"""
    size = _setting("DOUBAO_IMAGE_SIZE", "2K").upper()
    if size not in {"1K", "2K", "4K"}:
        raise ValueError("DOUBAO_IMAGE_SIZE 只支持 1K、2K 或 4K")
    return size


@asynccontextmanager
async def lifespan(app):
    ensure_data()
    load_collection()
    yield


app = FastAPI(title="红楼梦对话", lifespan=lifespan)


class ChatReq(BaseModel):
    message: str
    role: str = ""
    history: list = []


def _refine_classic_context_emotion(user_text, emotion):
    """修正规则关键词容易误判的《红楼梦》典型语境。"""
    text = str(user_text or "")
    result = dict(emotion or {})

    # 葬花诗写的是伤春、自怜与身世之悲；“笑痴”是旁人讥笑，不代表黛玉开心或愤怒。
    if "葬花" in text or ("葬侬" in text and ("知是谁" in text or "笑痴" in text)):
        result.update(emotion="悲伤", source="user")
        return result

    # “口脂好吃”是宝玉以吃胭脂打趣的俏皮语境，不是平静陈述。
    if "口脂" in text and any(word in text for word in ("好吃", "甚是", "打趣", "玩笑")):
        result.update(emotion="开心", source="user")
    return result


def _infer_emotion_with_bailian(user_text, messages, role):
    """让百炼 Qwen 按语境识别本轮情绪；失败时交给关键词规则回退。"""
    api_key = _setting("DASHSCOPE_API_KEY", "") or _setting("ALIYUN_API_KEY", "")
    if not api_key:
        return None

    reply_text = "\n".join(
        f"{item.get('speaker', '人物')}: {item.get('text', '')}"
        for item in (messages or [])
        if isinstance(item, dict) and item.get("text")
    )[-6000:]
    prompt = f"""你是《红楼梦》对话中的情绪标注器。请结合语境判断本轮对话结束时“{role or '对话人物'}”应呈现的表情。
不要只按单个字词匹配；要理解诗句、反讽、打趣、动作和说话语气。例如“侬今葬花人笑痴，他年葬侬知是谁”表达悲伤，不是愤怒；“袭人的口脂甚是好吃”是俏皮打趣，不是平静陈述。这些只是例子，请按语义判断其他表达。

规则：
1. 用户明确要求人物呈现某种情绪时优先采用用户要求。
2. 否则根据人物本轮回复及动作描写判断人物情绪。
3. 不确定时选“平静”。
4. 只能从以下标签选一个：平静、开心、愤怒、悲伤、惊讶、害羞。
只返回 JSON：{{"emotion":"标签","source":"user 或 assistant 或 default"}}

用户消息：{str(user_text or '')[:2000]}
人物本轮回复：{reply_text or '（没有人物回复文本）'}"""
    try:
        client = OpenAI(
            api_key=api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        )
        response = client.chat.completions.create(
            model=_setting("ALIYUN_EMOTION_MODEL", "qwen-plus"),
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0,
            max_tokens=100,
        )
        data = json.loads(response.choices[0].message.content or "{}")
        valid_emotions = {"平静", "开心", "愤怒", "悲伤", "惊讶", "害羞"}
        emotion = data.get("emotion")
        if emotion not in valid_emotions:
            return None
        source = data.get("source")
        if source not in {"user", "assistant", "default"}:
            source = "assistant" if reply_text else "default"
        return {"role": role, "emotion": emotion, "source": source}
    except Exception as exc:
        # 不记录请求正文或凭据；语义分类失败时静默使用本地回退规则。
        logger.warning("百炼情绪识别失败，使用本地规则回退（%s）", type(exc).__name__)
        return None


@app.get("/", response_class=HTMLResponse)
def index():
    return get_html()


@app.post("/api/chat")
def chat(req: ChatReq):
    try:
        messages = ask(req.message, role=req.role, history=req.history)
        fallback_emotion = _refine_classic_context_emotion(
            req.message, infer_emotion(req.message, messages, req.role)
        )
        emotion = _infer_emotion_with_bailian(req.message, messages, fallback_emotion.get("role"))
        if emotion is None:
            emotion = fallback_emotion
        return JSONResponse({"messages": messages, "emotion": emotion})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/emotion-image")
def emotion_image(role: str, emotion: str = "平静"):
    """每次请求均调用火山方舟 Seedream 生成新图，不使用本地图片缓存。"""
    try:
        prompt = build_prompt(role, emotion)
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=400)

    api_key = _load_image_api_key()
    if not api_key:
        return JSONResponse(
            {"error": "未配置 DOUBAO_API_KEY，请在项目根目录 .env 中设置"},
            status_code=503,
        )

    try:
        image_size = _image_size_setting()
    except ValueError as e:
        return JSONResponse({"error": str(e)}, status_code=500)

    model = _setting("DOUBAO_IMAGE_MODEL", "doubao-seedream-5-5-261028")
    api_url = _setting(
        "DOUBAO_IMAGE_API_URL",
        "https://ark.cn-beijing.volces.com/api/v3/images/generations",
    )
    payload = {
        "model": model,
        "prompt": prompt,
        "size": image_size,
        "response_format": "url",
        "output_format": "png",
        "watermark": False,
        "n": 1,
    }
    try:
        upstream = requests.post(
            api_url,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=(10, 120),
        )
    except requests.Timeout:
        return JSONResponse({"error": "豆包 Seedream 生图超时，请稍后重试"}, status_code=504)
    except requests.RequestException:
        return JSONResponse({"error": "暂时无法连接火山方舟生图服务"}, status_code=502)

    if upstream.status_code != 200:
        try:
            error_body = upstream.json()
            error_code = str(error_body.get("error", {}).get("code", error_body.get("code", "")))
            error_message = str(error_body.get("error", {}).get("message", error_body.get("message", "")))[:240]
        except (ValueError, AttributeError):
            error_code, error_message = "", ""
        # 上游只返回错误信息，不透传请求头或 API Key。
        if upstream.status_code in (401, 403):
            friendly = "火山方舟 API Key 无效或没有该 Seedream 模型调用权限，请检查 API Key 和模型开通状态"
        elif error_code in {"InvalidEndpointOrModel.NotFound", "ModelNotOpen"}:
            friendly = "Seedream 模型 ID 不存在或尚未开通，请在火山方舟开通模型；若账号要求使用推理接入点，请配置 Endpoint ID"
        else:
            friendly = error_message or "Seedream 暂时无法生成图片"
        return JSONResponse(
            {"error": f"{error_code}: {friendly}" if error_code else friendly},
            status_code=upstream.status_code if upstream.status_code in (400, 401, 403, 429) else 502,
        )

    try:
        image_url = upstream.json()["data"][0]["url"]
    except (ValueError, KeyError, IndexError, TypeError):
        return JSONResponse({"error": "Seedream 接口没有返回图片地址"}, status_code=502)

    try:
        image_response = requests.get(image_url, timeout=(10, 60))
        image_response.raise_for_status()
    except requests.Timeout:
        return JSONResponse({"error": "生成完成，但下载图片超时"}, status_code=504)
    except requests.RequestException:
        return JSONResponse({"error": "生成完成，但读取图片失败"}, status_code=502)
    image_type = image_response.headers.get("Content-Type", "image/png").split(";")[0]
    if not image_type.startswith("image/"):
        return JSONResponse({"error": "Seedream 返回的内容不是图片"}, status_code=502)

    return Response(
        content=image_response.content,
        media_type=image_type,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Pragma": "no-cache",
            "X-Emotion-Image": "generated",
            "X-Image-Model": model,
        },
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8300)
