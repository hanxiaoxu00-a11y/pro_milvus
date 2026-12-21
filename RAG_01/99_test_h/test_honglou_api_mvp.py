# -*- coding: utf-8 -*-
"""红楼梦情绪配图 MVP 的接口测试（不启动 lifespan、不访问 Milvus / 通义 / 生图网络）。"""

import unittest
from unittest import mock

from fastapi.testclient import TestClient

import my_honglou_server as server
from my_honglou_emotion import ImageGenerationError


class HonglouApiMvpTests(unittest.TestCase):
    def setUp(self):
        # 不写 with TestClient(...)，避免触发 lifespan 中的 Milvus 建表/加载。
        self.client = TestClient(server.app)

    def tearDown(self):
        self.client.close()

    def test_index_contains_portrait_panel(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn('id="portraitPanel"', resp.text)
        self.assertIn("对面人物", resp.text)

    def test_chat_adds_assistant_emotion(self):
        fake = [{"speaker": "林黛玉", "text": "（大怒）你竟敢这样说！"}]
        with mock.patch.object(server, "ask", return_value=fake) as ask:
            resp = self.client.post(
                "/api/chat",
                json={"message": "你太无礼了", "role": "林黛玉", "history": []},
            )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["messages"], fake)
        self.assertEqual(
            data["emotion"],
            {"role": "林黛玉", "emotion": "愤怒", "source": "assistant"},
        )
        ask.assert_called_once()

    def test_chat_user_anger_changes_emotion(self):
        fake = [{"speaker": "贾宝玉", "text": "（赔笑）好妹妹别恼。"}]
        with mock.patch.object(server, "ask", return_value=fake):
            resp = self.client.post(
                "/api/chat",
                json={"message": "你气死我了！", "role": "", "history": []},
            )
        self.assertEqual(
            resp.json()["emotion"],
            {"role": "贾宝玉", "emotion": "愤怒", "source": "user"},
        )

    def test_image_endpoint_returns_cached_or_generated_bytes(self):
        fake = {"data": b"\xff\xd8\xfffake-jpeg", "media_type": "image/jpeg", "cache_hit": False}
        with mock.patch.object(server, "get_emotion_image", return_value=fake) as getter:
            resp = self.client.get("/api/emotion-image", params={"role": "林黛玉", "emotion": "愤怒"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers["content-type"], "image/jpeg")
        self.assertEqual(resp.headers["x-emotion-image"], "generated")
        self.assertIn("immutable", resp.headers["cache-control"])
        self.assertEqual(resp.content, fake["data"])
        getter.assert_called_once_with("林黛玉", "愤怒")

    def test_image_endpoint_marks_cache_hit(self):
        fake = {"data": b"\xff\xd8\xffcached", "media_type": "image/jpeg", "cache_hit": True}
        with mock.patch.object(server, "get_emotion_image", return_value=fake):
            resp = self.client.get("/api/emotion-image", params={"role": "林黛玉", "emotion": "愤怒"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers["x-emotion-image"], "cache")

    def test_image_endpoint_returns_retry_after_on_rate_limit(self):
        error = ImageGenerationError("免费生图额度正忙，稍后会自动重试", 429, 37)
        with mock.patch.object(server, "get_emotion_image", side_effect=error):
            resp = self.client.get("/api/emotion-image", params={"role": "林黛玉", "emotion": "开心"})
        self.assertEqual(resp.status_code, 429)
        self.assertEqual(resp.headers["retry-after"], "37")
        self.assertEqual(resp.json()["retry_after"], 37)
        self.assertIn("稍后", resp.json()["error"])

    def test_image_endpoint_rejects_unknown_emotion(self):
        with mock.patch.object(server, "get_emotion_image", side_effect=ValueError("不支持的情绪")):
            resp = self.client.get("/api/emotion-image", params={"role": "林黛玉", "emotion": "嫉妒"})
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"], "不支持的情绪")


if __name__ == "__main__":
    unittest.main(verbosity=2)
