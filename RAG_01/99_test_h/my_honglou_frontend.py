# =============================================================================
# 红楼梦 — 前端页面
# =============================================================================
# 用法：先启动后端 my_honglou_server.py，再用浏览器打开 http://127.0.0.1:8300
# 页面不显示原文，只显示：
#   - 角色说的话（一条消息一条话）
#   - 动作 / 旁白（作为系统消息单独列出）
# =============================================================================

HTML = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>红楼梦对话</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; background: #f6f2ec; color: #2b2320;
    font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
    height: 100vh; display: flex; flex-direction: column; overflow: hidden;
  }
  header { padding: 14px 20px; background: #7a1f2b; color: #f6f2ec; flex-shrink: 0; }
  header h1 { margin: 0; font-size: 18px; font-weight: 600; }
  header p { margin: 4px 0 0; font-size: 12px; opacity: .8; }
  .workspace { flex: 1; min-height: 0; display: flex; }
  #chat { flex: 1; min-width: 0; overflow-y: auto; padding: 18px 20px; }
  .portrait {
    width: 252px; flex: 0 0 252px; padding: 22px 18px; overflow-y: auto;
    background: #efe7db; border-right: 1px solid #e0d4c4;
    display: flex; flex-direction: column; align-items: center; gap: 14px;
  }
  .portrait-frame {
    position: relative; width: 204px; height: 204px; flex: 0 0 204px;
    border-radius: 16px; overflow: hidden; border: 1px solid #d9c8b3;
    background: linear-gradient(145deg, #e9ddcf, #f8f1e7);
    box-shadow: 0 6px 18px rgba(86, 53, 38, .12);
    display: flex; align-items: center; justify-content: center;
  }
  .portrait-frame img {
    width: 100%; height: 100%; object-fit: cover; display: block;
    transition: opacity .2s;
  }
  .portrait-frame img[hidden], .portrait-placeholder[hidden] { display: none; }
  .portrait-placeholder {
    color: #9b806b; font-size: 14px; letter-spacing: 2px; text-align: center;
    line-height: 1.8; padding: 12px; white-space: pre-line;
  }
  .portrait-info { text-align: center; max-width: 100%; }
  .portrait-name { font-size: 18px; font-weight: 600; color: #5e1f25; }
  .portrait-emotion { margin-top: 6px; font-size: 14px; color: #7a4a3a; }
  .portrait-status { margin-top: 6px; min-height: 18px; font-size: 12px; color: #8c7663; line-height: 1.55; }
  .portrait.loading .portrait-frame img { opacity: .45; }
  .row { display: flex; margin: 10px 0; }
  .row.userside { justify-content: flex-end; }
  .bubble {
    max-width: 78%; padding: 10px 14px; border-radius: 12px;
    background: #fff; border: 1px solid #e6ddd2; line-height: 1.7;
    font-size: 15px; white-space: pre-wrap; word-break: break-word;
  }
  .userside .bubble { background: #556b2f; color: #fff; border-color: #556b2f; }
  .speaker { font-size: 12px; color: #8a6d5b; margin-bottom: 4px; }
  .narration {
    margin: 8px auto; text-align: center; font-size: 12px;
    color: #8a7a6a; font-style: italic; max-width: 86%;
  }
  footer { padding: 12px 20px 16px; background: #fff; border-top: 1px solid #e6ddd2; flex-shrink: 0; }
  .controls { display: flex; gap: 10px; margin-bottom: 10px; flex-wrap: wrap; }
  select, input[type=text], button {
    font-family: inherit; font-size: 14px; padding: 8px 10px;
    border: 1px solid #d9cfc2; border-radius: 8px; background: #fff; color: #2b2320;
  }
  input[type=text] { flex: 1; min-width: 0; }
  button { background: #7a1f2b; color: #fff; border-color: #7a1f2b; cursor: pointer; }
  button:disabled { opacity: .5; cursor: default; }
  .inputline { display: flex; gap: 10px; }
  @media (max-width: 720px) {
    .workspace { flex-direction: column; }
    .portrait {
      width: 100%; flex: 0 0 auto; flex-direction: row; align-items: center;
      justify-content: flex-start; padding: 10px 16px; gap: 12px;
      border-right: 0; border-bottom: 1px solid #e0d4c4; overflow: visible;
    }
    .portrait-frame { width: 86px; height: 86px; flex: 0 0 86px; border-radius: 12px; }
    .portrait-placeholder { font-size: 11px; letter-spacing: 1px; padding: 4px; }
    .portrait-info { text-align: left; }
    .portrait-name { font-size: 16px; }
    .portrait-emotion { margin-top: 3px; font-size: 13px; }
    .portrait-status { margin-top: 3px; }
    #chat { padding: 14px; }
    .bubble { max-width: 88%; }
    footer { padding: 10px 14px 12px; }
  }
</style>
</head>
<body>
<header>
  <h1>红楼梦对话</h1>
  <p>基于 Milvus 检索 · 不显示原文 · 动作以旁白形式单独列出</p>
</header>

<main class="workspace">
  <aside class="portrait" id="portraitPanel" aria-label="对面人物表情图">
    <div class="portrait-frame">
      <div class="portrait-placeholder" id="portraitPlaceholder">对面人物
表情图</div>
      <img id="portraitImg" alt="" hidden>
    </div>
    <div class="portrait-info">
      <div class="portrait-name" id="portraitName">尚未选择人物</div>
      <div class="portrait-emotion" id="portraitEmotion">开始对话后出现</div>
      <div class="portrait-status" id="portraitStatus"></div>
    </div>
  </aside>
  <div id="chat"></div>
</main>

<footer>
  <div class="controls">
    <select id="role">
      <option value="">自动选角色</option>
      <option value="林黛玉">林黛玉</option>
      <option value="薛宝钗">薛宝钗</option>
      <option value="贾宝玉">贾宝玉</option>
      <option value="王熙凤">王熙凤</option>
      <option value="贾母">贾母</option>
      <option value="史湘云">史湘云</option>
      <option value="晴雯">晴雯</option>
      <option value="袭人">袭人</option>
      <option value="探春">探春</option>
    </select>
    <button id="clear" type="button">清空对话</button>
  </div>
  <div class="inputline">
    <input id="q" type="text" placeholder="想跟他们说点什么…（回车发送）">
    <button id="send" type="button">发送</button>
  </div>
</footer>

<script>
const chat = document.getElementById("chat");
const qEl = document.getElementById("q");
const sendBtn = document.getElementById("send");
const roleEl = document.getElementById("role");
const clearBtn = document.getElementById("clear");
const portraitPanel = document.getElementById("portraitPanel");
const portraitPlaceholder = document.getElementById("portraitPlaceholder");
const portraitImg = document.getElementById("portraitImg");
const portraitName = document.getElementById("portraitName");
const portraitEmotion = document.getElementById("portraitEmotion");
const portraitStatus = document.getElementById("portraitStatus");

let history = [];   // 传给后端的上下文（只存说话内容，不存原文）
const SOURCE_LABELS = {
  assistant: "随人物语气变化",
  user: "随你的话变化",
  default: "未检测到明显情绪",
};
let portraitToken = 0;
let portraitTimer = null;
let portraitAbort = null;

function addUser(text) {
  const row = document.createElement("div");
  row.className = "row userside";
  const b = document.createElement("div");
  b.className = "bubble";
  b.textContent = text;
  row.appendChild(b);
  chat.appendChild(row);
  chat.scrollTop = chat.scrollHeight;
}

function addNarration(text) {
  const d = document.createElement("div");
  d.className = "narration";
  d.textContent = "（" + text + "）";
  chat.appendChild(d);
  chat.scrollTop = chat.scrollHeight;
}

function addSpeech(speaker, text) {
  const row = document.createElement("div");
  row.className = "row";
  const b = document.createElement("div");
  b.className = "bubble";
  const s = document.createElement("div");
  s.className = "speaker";
  s.textContent = speaker;
  b.appendChild(s);
  b.appendChild(document.createTextNode(text));
  row.appendChild(b);
  chat.appendChild(row);
  chat.scrollTop = chat.scrollHeight;
}

// 把“（……）”这种动作/神态从说的话里拆出来，当旁白显示
function splitAction(text) {
  const actions = [];
  const speech = text.replace(/（([^）]*)）/g, (m, a) => { actions.push(a.trim()); return ""; })
                     .replace(/\\(([^)]*)\\)/g, (m, a) => { actions.push(a.trim()); return ""; })
                     .trim();
  return { actions, speech };
}

function stopPortraitWork() {
  if (portraitTimer) {
    clearTimeout(portraitTimer);
    portraitTimer = null;
  }
  if (portraitAbort) {
    portraitAbort.abort();
    portraitAbort = null;
  }
}

function resetPortrait(title, hint) {
  portraitToken++;
  stopPortraitWork();
  portraitPanel.classList.remove("loading");
  if (portraitImg.src.startsWith("blob:")) URL.revokeObjectURL(portraitImg.src);
  portraitImg.hidden = true;
  portraitImg.removeAttribute("src");
  portraitImg.alt = "";
  portraitPlaceholder.hidden = false;
  portraitName.textContent = title || "尚未选择人物";
  portraitEmotion.textContent = hint || "";
  portraitStatus.textContent = "";
}

function sourceLabel(source) {
  return SOURCE_LABELS[source] || "";
}

function showEmotion(info) {
  const role = info && info.role ? String(info.role) : "";
  const emotion = info && info.emotion ? String(info.emotion) : "平静";
  const source = info && info.source ? String(info.source) : "default";
  if (!role) {
    resetPortrait("暂无可展示人物", "当前回复未匹配到内置人物");
    return;
  }

  const token = ++portraitToken;
  stopPortraitWork();
  portraitName.textContent = role;
  portraitEmotion.textContent = "当前情绪：" + emotion;

  // 每次聊天都请求新图；先清除旧图，避免生成失败时旧表情被误认为新结果。
  if (portraitImg.src.startsWith("blob:")) URL.revokeObjectURL(portraitImg.src);
  portraitImg.hidden = true;
  portraitImg.removeAttribute("src");
  portraitImg.alt = "";
  portraitPlaceholder.hidden = false;
  portraitPanel.classList.add("loading");
  portraitStatus.textContent = "表情绘制中…";
  loadPortrait(role, emotion, source, token, 0);
}

async function loadPortrait(role, emotion, source, token, attempt) {
  if (token !== portraitToken) return;
  const controller = new AbortController();
  portraitAbort = controller;
  try {
    const url = "/api/emotion-image?role=" + encodeURIComponent(role)
      + "&emotion=" + encodeURIComponent(emotion);
    const resp = await fetch(url, { signal: controller.signal });
    const type = resp.headers.get("content-type") || "";
    if (resp.ok && type.indexOf("image/") === 0) {
      const blob = await resp.blob();
      if (token !== portraitToken) return;
      const objectUrl = URL.createObjectURL(blob);
      if (portraitImg.src.startsWith("blob:")) URL.revokeObjectURL(portraitImg.src);
      portraitImg.src = objectUrl;
      portraitImg.alt = role + "的" + emotion + "表情图";
      portraitImg.hidden = false;
      portraitPlaceholder.hidden = true;
      portraitPanel.classList.remove("loading");
      portraitStatus.textContent = sourceLabel(source);
      return;
    }

    let data = {};
    try { data = await resp.json(); } catch (e) {}
    if (token !== portraitToken) return;
    if ((resp.status === 429 || resp.status === 502 || resp.status === 503) && attempt < 5) {
      let wait = Number(data.retry_after);
      if (!(wait > 0)) wait = resp.status === 429 ? 45 : 5;
      wait = Math.max(1, Math.ceil(wait));
      portraitStatus.textContent = "画师正忙，" + wait + " 秒后重试…";
      portraitTimer = setTimeout(function () {
        if (token === portraitToken) loadPortrait(role, emotion, source, token, attempt + 1);
      }, wait * 1000);
      return;
    }
    portraitPanel.classList.remove("loading");
    portraitStatus.textContent = data.error || "表情图暂不可用，不影响对话";
  } catch (e) {
    if (e && e.name === "AbortError") return;
    if (token !== portraitToken) return;
    if (attempt < 3) {
      portraitStatus.textContent = "表情图加载失败，3 秒后重试…";
      portraitTimer = setTimeout(function () {
        if (token === portraitToken) loadPortrait(role, emotion, source, token, attempt + 1);
      }, 3000);
    } else {
      portraitPanel.classList.remove("loading");
      portraitStatus.textContent = "表情图暂不可用，不影响对话";
    }
  }
}

async function send() {
  const question = qEl.value.trim();
  if (!question) return;
  qEl.value = "";
  sendBtn.disabled = true;
  addUser(question);
  history.push({ role: "user", text: question });

  try {
    const resp = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: question, role: roleEl.value, history: history.slice(0, -1) }),
    });
    const data = await resp.json();
    if (data.error) {
      addNarration("出错了：" + data.error);
    } else {
      for (const m of data.messages) {
        const { actions, speech } = splitAction(m.text || "");
        for (const a of actions) {
          if (a) addNarration(a);
        }
        if (speech) {
          addSpeech(m.speaker || "旁白", speech);
          history.push({ role: "assistant", speaker: m.speaker, text: speech });
        }
      }
      if (data.emotion) showEmotion(data.emotion);
    }
  } catch (e) {
    addNarration("请求失败：" + e.message);
  }
  sendBtn.disabled = false;
  qEl.focus();
}

sendBtn.addEventListener("click", send);
qEl.addEventListener("keydown", (e) => { if (e.key === "Enter") send(); });
clearBtn.addEventListener("click", () => {
  chat.innerHTML = "";
  history = [];
  resetPortrait("尚未选择人物", "开始对话后出现");
  qEl.focus();
});
</script>
</body>
</html>
"""


def get_html():
    return HTML
