"""stop_if_xiaoai_is_playing routing: MIoT stop_command vs ubus player_pause."""

import asyncio
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from xiaogpt.config import Config
from xiaogpt.security import SecretCipher
from xiaogpt.xiaogpt import MiGPT


class StopModeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.cipher = SecretCipher(Path(self.temp.name) / "test.key")
        self.bot = MiGPT(
            Config(
                account="a", password="b", api_key="k", mi_did="123", mute_xiaoai=True
            ),
            cipher=self.cipher,
        )
        self.bot.device_id = "dev"

    async def asyncTearDown(self):
        await self.bot.close()
        self.temp.cleanup()

    def _wire(self, *, playing=True):
        self.bot.mina_service = SimpleNamespace(
            player_get_status=AsyncMock(return_value={"status": 1 if playing else 0}),
            player_pause=AsyncMock(),
        )
        self.bot.miio_service = SimpleNamespace()

    async def test_default_miot_sends_3_4_without_pause(self):
        self._wire()
        with patch("xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock) as cmd:
            await self.bot.stop_if_xiaoai_is_playing()
        cmd.assert_awaited_once_with(self.bot.miio_service, "123", "3-4")
        self.bot.mina_service.player_pause.assert_not_awaited()

    async def test_miot_failure_falls_back_to_pause(self):
        self._wire()
        with patch("xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock) as cmd:
            cmd.side_effect = RuntimeError("boom")
            await self.bot.stop_if_xiaoai_is_playing()
        self.bot.mina_service.player_pause.assert_awaited_once_with("dev")

    async def test_ubus_mode_only_pauses(self):
        self.bot.config.stop_mode = "ubus"
        self._wire()
        with patch("xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock) as cmd:
            await self.bot.stop_if_xiaoai_is_playing()
        cmd.assert_not_awaited()
        self.bot.mina_service.player_pause.assert_awaited_once_with("dev")

    async def test_both_mode_does_miot_then_pause(self):
        self.bot.config.stop_mode = "both"
        self._wire()
        with patch("xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock) as cmd:
            await self.bot.stop_if_xiaoai_is_playing()
        cmd.assert_awaited_once()
        self.bot.mina_service.player_pause.assert_awaited_once_with("dev")

    async def test_custom_stop_command_is_used(self):
        self.bot.config.stop_command = "5-4 停止播放 #0"
        self._wire()
        with patch("xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock) as cmd:
            await self.bot.stop_if_xiaoai_is_playing()
        cmd.assert_awaited_once_with(self.bot.miio_service, "123", "5-4 停止播放 #0")

    async def test_not_playing_sends_nothing(self):
        self._wire(playing=False)
        with patch("xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock) as cmd:
            await self.bot.stop_if_xiaoai_is_playing()
        cmd.assert_not_awaited()
        self.bot.mina_service.player_pause.assert_not_awaited()

    async def test_dedupe_applies_across_callers(self):
        self._wire()
        with patch("xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock) as cmd:
            # run_forever and poll_latest_ask both call this within the same window
            await self.bot.stop_if_xiaoai_is_playing()
            await self.bot.stop_if_xiaoai_is_playing()
            cmd.assert_awaited_once()
            # after the gap a second directive is allowed
            self.bot._last_stop_at -= 10
            await self.bot.stop_if_xiaoai_is_playing()
            self.assertEqual(cmd.await_count, 2)
            self.bot.mina_service.player_pause.assert_not_awaited()

    async def test_concurrent_callers_send_one_directive(self):
        # run_forever and poll_latest_ask await stop_if_xiaoai_is_playing at the
        # same time; the status check yields, so both pass the pre-check gap.
        # Observed on a real device: two "MIoT stop" lines within one second.
        self._wire()
        with patch("xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock) as cmd:
            await asyncio.gather(
                self.bot.stop_if_xiaoai_is_playing(),
                self.bot.stop_if_xiaoai_is_playing(),
            )
        cmd.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
