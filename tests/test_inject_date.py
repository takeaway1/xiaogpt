"""inject_date: prepend today's date to the system prompt inside Chatbot._messages."""

import unittest

from xiaogpt.bot import Chatbot
from xiaogpt.config import Config
from xiaogpt.utils import today_stamp


class InjectDateTests(unittest.TestCase):
    def _bot(self, **overrides):
        cfg = Config(account="a", password="b", api_key="k", **overrides)
        return Chatbot(cfg)

    def _system_text(self, bot, query="hi"):
        msgs = bot._messages(query)
        self.assertEqual(msgs[-1].role, "user")
        systems = [m for m in msgs if m.role == "system"]
        if not systems:
            return ""
        parts = systems[0].parts
        # republic packs system text as a tuple of Text parts (or a plain str)
        if isinstance(parts, str):
            return parts
        return "".join(getattr(p, "text", str(p)) for p in parts)

    def test_default_off_keeps_prompt_verbatim(self):
        bot = self._bot(prompt="请用300字以内回答")
        self.assertEqual(self._system_text(bot), "请用300字以内回答")

    def test_on_prepends_date(self):
        bot = self._bot(prompt="请用300字以内回答", inject_date=True)
        text = self._system_text(bot)
        self.assertTrue(text.startswith("今天是"), text)
        self.assertEqual(text, today_stamp() + "请用300字以内回答")

    def test_on_with_empty_prompt_still_injects(self):
        bot = self._bot(prompt="", inject_date=True)
        self.assertEqual(self._system_text(bot), today_stamp())

    def test_today_stamp_format(self):
        import re

        self.assertRegex(
            today_stamp(), r"^今天是\d{4}年\d{1,2}月\d{1,2}日，星期[一二三四五六日]。$"
        )


if __name__ == "__main__":
    unittest.main()
