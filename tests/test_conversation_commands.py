"""Regression: _conversation_command already covers ASR variants (no change in source)."""

import unittest

from xiaogpt.config import Config
from xiaogpt.xiaogpt import MiGPT


class ConversationCommandTests(unittest.TestCase):
    def setUp(self):
        self.bot = MiGPT.__new__(MiGPT)
        self.bot.config = Config()

    def test_start_variants(self):
        for q in (
            "开始持续对话",
            "开始连续对话",
            "开启持续对话",
            "打开连续对话",
            "进入连续对话",
        ):
            self.assertEqual(self.bot._conversation_command(q), "start", q)

    def test_end_variants(self):
        for q in ("结束持续对话", "结束连续对话", "退出连续对话", "关闭连续对话"):
            self.assertEqual(self.bot._conversation_command(q), "end", q)

    def test_known_gap_stop_is_not_an_end_word(self):
        # Baseline `_conversation_command` lists 结束/退出/关闭 only. "停止持续对话"
        # is therefore *not* recognised; this test documents the gap instead of
        # hiding it. If a later change adds 停止 to end_words, update this test.
        self.assertIsNone(self.bot._conversation_command("停止持续对话"))

    def test_normal_question_is_not_a_command(self):
        self.assertIsNone(self.bot._conversation_command("帮我讲个笑话"))
        self.assertIsNone(self.bot._conversation_command("今天天气怎么样"))


if __name__ == "__main__":
    unittest.main()
