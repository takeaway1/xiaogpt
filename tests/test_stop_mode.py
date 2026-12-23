"""stop_if_xiaoai_is_playing routing: MIoT stop_command vs ubus player_pause."""

import asyncio
import logging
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

    def _wire(self, *, playing=True, mode="miot"):
        # Most tests here exercise the MIoT path explicitly; the shipped default is ubus.
        self.bot.config.stop_mode = mode
        self.bot.mina_service = SimpleNamespace(
            player_get_status=AsyncMock(return_value={"status": 1 if playing else 0}),
            player_pause=AsyncMock(),
        )
        self.bot.miio_service = SimpleNamespace()

    async def test_default_miot_sends_3_4_without_pause(self):
        self._wire()
        with patch(
            "xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock, return_value=0
        ) as cmd:
            await self.bot.stop_if_xiaoai_is_playing()
        cmd.assert_awaited_once_with(self.bot.miio_service, "123", "3-4 []")
        self.bot.mina_service.player_pause.assert_not_awaited()

    async def test_miot_failure_falls_back_to_pause(self):
        self._wire()
        with patch(
            "xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock, return_value=0
        ) as cmd:
            cmd.side_effect = RuntimeError("boom")
            await self.bot.stop_if_xiaoai_is_playing()
        self.bot.mina_service.player_pause.assert_awaited_once_with("dev")

    async def test_ubus_mode_only_pauses(self):
        self._wire(mode="ubus")
        with patch(
            "xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock, return_value=0
        ) as cmd:
            await self.bot.stop_if_xiaoai_is_playing()
        cmd.assert_not_awaited()
        self.bot.mina_service.player_pause.assert_awaited_once_with("dev")

    async def test_both_mode_does_miot_then_pause(self):
        self._wire(mode="both")
        with patch(
            "xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock, return_value=0
        ) as cmd:
            await self.bot.stop_if_xiaoai_is_playing()
        cmd.assert_awaited_once()
        self.bot.mina_service.player_pause.assert_awaited_once_with("dev")

    async def test_custom_stop_command_is_used(self):
        self.bot.config.stop_command = "5-4 停止播放 #0"
        self._wire()
        with patch(
            "xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock, return_value=0
        ) as cmd:
            await self.bot.stop_if_xiaoai_is_playing()
        cmd.assert_awaited_once_with(self.bot.miio_service, "123", "5-4 停止播放 #0")

    async def test_not_playing_sends_nothing(self):
        self._wire(playing=False)
        with patch(
            "xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock, return_value=0
        ) as cmd:
            await self.bot.stop_if_xiaoai_is_playing()
        cmd.assert_not_awaited()
        self.bot.mina_service.player_pause.assert_not_awaited()

    async def test_dedupe_applies_across_callers(self):
        self._wire()
        with patch(
            "xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock, return_value=0
        ) as cmd:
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
        with patch(
            "xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock, return_value=0
        ) as cmd:
            await asyncio.gather(
                self.bot.stop_if_xiaoai_is_playing(),
                self.bot.stop_if_xiaoai_is_playing(),
            )
        cmd.assert_awaited_once()

    async def test_argless_action_is_dispatched_not_prop_read(self):
        # Regression from a real device: a bare "3-4" returned [None] because
        # miio_command routed it to miio_get_props. Must be sent as "3-4 []".
        from miservice import miio_command

        from xiaogpt.xiaogpt import _ensure_action_args

        self.assertEqual(_ensure_action_args("3-4"), "3-4 []")
        self.assertEqual(_ensure_action_args("7-1"), "7-1 []")
        self.assertEqual(_ensure_action_args("3-4 []"), "3-4 []")
        self.assertEqual(_ensure_action_args("5-4 停止播放 #0"), "5-4 停止播放 #0")
        self.assertEqual(_ensure_action_args("7-1 小爱同学 #0"), "7-1 小爱同学 #0")

        svc = SimpleNamespace(
            miot_action=AsyncMock(return_value=0),
            miio_get_props=AsyncMock(return_value=[None]),
            device_list=AsyncMock(return_value=[]),
        )
        # Without the guard: prop read, no action.
        await miio_command(svc, "123", "3-4")
        self.assertEqual(svc.miot_action.await_count, 0)
        self.assertEqual(svc.miio_get_props.await_count, 1)
        # With the guard: the action is dispatched.
        await miio_command(svc, "123", _ensure_action_args("3-4"))
        self.assertEqual(svc.miot_action.await_count, 1)
        svc.miot_action.assert_awaited_once_with("123", (3, 4), [])

    async def test_miot_error_code_falls_back_to_pause(self):
        # Real device: L15A answers -704220008 "invalid ID" for 3-4 Stop.
        self._wire()
        with patch(
            "xiaogpt.xiaogpt.miio_command",
            new_callable=AsyncMock,
            return_value=-704220008,
        ) as cmd:
            await self.bot.stop_if_xiaoai_is_playing()
        cmd.assert_awaited_once()
        self.bot.mina_service.player_pause.assert_awaited_once_with("dev")

    async def test_prop_read_result_falls_back_to_pause(self):
        # A bare "3-4" is routed to a prop read and yields [None]; must not count as success.
        self._wire()
        with patch(
            "xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock, return_value=[None]
        ) as cmd:
            await self.bot.stop_if_xiaoai_is_playing()
        self.bot.mina_service.player_pause.assert_awaited_once_with("dev")

    async def test_shipped_default_is_ubus(self):
        self.assertEqual(Config().stop_mode, "ubus")


class WakeupDirectiveTests(unittest.IsolatedAsyncioTestCase):
    def _bot(self, **overrides):
        bot = MiGPT.__new__(MiGPT)
        bot.config = Config(hardware="L15A", mi_did="123", **overrides)
        bot.miio_service = SimpleNamespace()
        bot.log = logging.getLogger("wakeup-test")
        return bot

    async def test_default_directive_carries_wake_word_as_argument(self):
        # "7-1 <wake word>" has an argument token, so miio_command dispatches it
        # as an action (verified against miservice 3.0.1 routing). No [] is added.
        bot = self._bot()
        with patch(
            "xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock, return_value=0
        ) as cmd:
            await bot.wakeup_xiaoai()
        cmd.assert_awaited_once_with(bot.miio_service, "123", "7-1 小爱同学")

    async def test_silent_arg_is_appended(self):
        bot = self._bot(wakeup_silent_arg="#0")
        with patch(
            "xiaogpt.xiaogpt.miio_command", new_callable=AsyncMock, return_value=0
        ) as cmd:
            await bot.wakeup_xiaoai()
        cmd.assert_awaited_once_with(bot.miio_service, "123", "7-1 小爱同学 #0")


if __name__ == "__main__":
    unittest.main()
