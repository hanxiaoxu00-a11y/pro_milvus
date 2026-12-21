# -*- coding: utf-8 -*-
"""红楼梦情绪配图 MVP 的离线回归测试（不访问真实生图网络）。"""

import os
import tempfile
import unittest
from unittest import mock

import my_honglou_emotion as emotion


class InferEmotionTests(unittest.TestCase):
    def test_user_anger_has_priority(self):
        got = emotion.infer_emotion(
            "你气死我了！",
            [{"speaker": "贾宝玉", "text": "（赔笑）好妹妹别恼。"}],
            "",
        )
        self.assertEqual(got, {"role": "贾宝玉", "emotion": "愤怒", "source": "user"})

    def test_assistant_angry_action(self):
        got = emotion.infer_emotion(
            "你今天怎么这样",
            [{"speaker": "晴雯", "text": "（大怒，拍案而起）你竟敢这样说话！"}],
            "",
        )
        self.assertEqual(got, {"role": "晴雯", "emotion": "愤怒", "source": "assistant"})

    def test_other_emotions(self):
        cases = [
            ("（拍手笑道）这个有趣极了！", "开心"),
            ("（红了眼眶，含泪低声道）罢了，不必再提。", "悲伤"),
            ("（愕然）竟有此事？", "惊讶"),
            ("（红了脸，低下头）公子别取笑我了。", "害羞"),
        ]
        for text, expected in cases:
            with self.subTest(expected=expected):
                got = emotion.infer_emotion("嗯", [{"speaker": "林黛玉", "text": text}], "林黛玉")
                self.assertEqual(got["emotion"], expected)
                self.assertEqual(got["source"], "assistant")

    def test_user_other_emotion_fallback(self):
        got = emotion.infer_emotion(
            "我好难过",
            [{"speaker": "探春", "text": "（递过茶来）先喝口茶吧。"}],
            "",
        )
        self.assertEqual(got, {"role": "探春", "emotion": "悲伤", "source": "user"})

    def test_default_calm(self):
        got = emotion.infer_emotion(
            "今天天气如何",
            [{"speaker": "贾母", "text": "（慢慢说道）今日倒还晴朗。"}],
            "",
        )
        self.assertEqual(got, {"role": "贾母", "emotion": "平静", "source": "default"})

    def test_negation_is_not_anger(self):
        got = emotion.infer_emotion(
            "你别生气了，我不是很生气",
            [{"speaker": "王熙凤", "text": "（笑道）这才像话。"}],
            "",
        )
        self.assertEqual(got["emotion"], "开心")
        self.assertEqual(got["source"], "assistant")

    def test_sneer_is_not_happy(self):
        got = emotion.infer_emotion(
            "你笑什么",
            [{"speaker": "王熙凤", "text": "（冷笑道）我笑你太天真。"}],
            "",
        )
        self.assertEqual(got["emotion"], "愤怒")
        self.assertEqual(got["source"], "assistant")

    def test_explicit_role_kept(self):
        got = emotion.infer_emotion("嗯", [{"speaker": "旁白", "text": "屋里很安静。"}], "探春")
        self.assertEqual(got["role"], "探春")

    def test_auto_unknown_role_not_imaged(self):
        got = emotion.infer_emotion("你好", [{"speaker": "刘姥姥", "text": "（笑道）给老太太请安。"}], "")
        self.assertEqual(got["role"], "")

    def test_prompt_is_fixed_not_chat_text(self):
        prompt = emotion.build_prompt("王熙凤", "愤怒")
        self.assertIn("furious angry expression", prompt)
        self.assertNotIn("王熙凤", prompt)
        self.assertNotIn("secret-chat-text", prompt)


class ImageCacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(__file__)))
        self.old_dir = emotion.IMAGE_DIR
        emotion.IMAGE_DIR = self.tmp.name

    def tearDown(self):
        emotion.IMAGE_DIR = self.old_dir
        self.tmp.cleanup()

    def test_cache_hit_avoids_second_upstream_call(self):
        fake = b"\xff\xd8\xff" + b"fake-jpeg-body"
        with mock.patch.object(emotion, "_fetch_upstream", return_value=(fake, "image/jpeg")) as fetch:
            first = emotion.get_emotion_image("林黛玉", "愤怒")
            second = emotion.get_emotion_image("林黛玉", "愤怒")
        self.assertFalse(first["cache_hit"])
        self.assertTrue(second["cache_hit"])
        self.assertEqual(first["data"], fake)
        self.assertEqual(second["data"], fake)
        self.assertEqual(fetch.call_count, 1)
        cache_name = f"{emotion.PROMPT_VERSION}_lin_daiyu_angry.jpg"
        self.assertTrue(os.path.isfile(os.path.join(self.tmp.name, cache_name)))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            emotion.get_emotion_image("不存在的人物", "愤怒")
        with self.assertRaises(ValueError):
            emotion.get_emotion_image("林黛玉", "不存在")

    def test_upstream_200_detects_image(self):
        resp = mock.Mock(status_code=200, headers={}, content=b"\x89PNG\r\n\x1a\n" + b"png-body")
        session = mock.Mock()
        session.get.return_value = resp
        with mock.patch.object(emotion.requests, "Session", return_value=session):
            data, media_type = emotion._fetch_upstream("prompt", 1)
        self.assertEqual(media_type, "image/png")
        self.assertTrue(data.startswith(b"\x89PNG"))
        self.assertFalse(session.trust_env)
        session.close.assert_called_once()

    def test_upstream_402_maps_to_retryable_429(self):
        resp = mock.Mock(status_code=402, headers={"Retry-After": "37"}, content=b"")
        session = mock.Mock()
        session.get.return_value = resp
        with mock.patch.object(emotion.requests, "Session", return_value=session):
            with self.assertRaises(emotion.ImageGenerationError) as ctx:
                emotion._fetch_upstream("prompt", 1)
        self.assertEqual(ctx.exception.status_code, 429)
        self.assertEqual(ctx.exception.retry_after, 37)

    def test_non_image_200_is_rejected(self):
        resp = mock.Mock(status_code=200, headers={}, content=b"<html>oops</html>")
        session = mock.Mock()
        session.get.return_value = resp
        with mock.patch.object(emotion.requests, "Session", return_value=session):
            with self.assertRaises(emotion.ImageGenerationError) as ctx:
                emotion._fetch_upstream("prompt", 1)
        self.assertEqual(ctx.exception.status_code, 502)

    def test_retry_after_parser(self):
        self.assertEqual(emotion._parse_retry_after("37", 45), 37)
        self.assertEqual(emotion._parse_retry_after("2.2", 45), 3)
        self.assertEqual(emotion._parse_retry_after(None, 45), 45)
        self.assertEqual(emotion._parse_retry_after("999", 45), 120)


if __name__ == "__main__":
    unittest.main(verbosity=2)
