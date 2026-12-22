"""HARDWARE_COMMAND_DICT must match the MIoT spec for the siid=7 speaker family."""

import unittest

from xiaogpt.config import HARDWARE_COMMAND_DICT


class HardwareCommandTests(unittest.TestCase):
    def test_siid7_family_wakes_up_with_7_1(self):
        # MIoT spec (miot-spec-v2 ...xiaomi-l15a:2 etc.): siid=7 action#1 = Wake Up,
        # action#3 = Play Text, action#4 = Execute Text Directive (not a wake-up).
        for hardware in ("L15A", "L17A", "X6A", "X10A", "X08E"):
            self.assertEqual(HARDWARE_COMMAND_DICT[hardware], ("7-3", "7-1"), hardware)

    def test_other_families_unchanged(self):
        self.assertEqual(HARDWARE_COMMAND_DICT["LX06"], ("5-1", "5-5"))
        self.assertEqual(HARDWARE_COMMAND_DICT["L05C"], ("5-3", "5-4"))


if __name__ == "__main__":
    unittest.main()
