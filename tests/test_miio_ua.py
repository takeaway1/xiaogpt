"""MIoT client identity: miservice.miioservice.UA_MIIO must be patched on import."""

import importlib
import os
import unittest
from unittest.mock import patch

import miservice.miioservice as miioservice


class MiioUserAgentTests(unittest.TestCase):
    def test_import_patches_stale_miservice_ua(self):
        miioservice.UA_MIIO = (
            "iOS-14.4-6.0.103-iPhone12,3--D7744744F7AF32F0544445285880DD63E47D9BE9"
            "-8816080-84A3F44E137B71AE-iPhone"
        )
        import xiaogpt.xiaogpt as xiaogpt_module

        importlib.reload(xiaogpt_module)
        self.assertEqual(miioservice.UA_MIIO, xiaogpt_module.MIIO_UA_IOS_18_5)
        self.assertTrue(miioservice.UA_MIIO.startswith("iOS-18.5-9.6.603-"))
        # PR #68 keeps the device fingerprint suffix unchanged
        self.assertTrue(
            miioservice.UA_MIIO.endswith("-8816080-84A3F44E137B71AE-iPhone")
        )

    def test_env_override_wins(self):
        custom = "Android-7.1.1-1.0.0-ONEPLUS A3010-136-8816080 APP/xiaomi.smarthome APPV/62830"
        with patch.dict(os.environ, {"XIAOGPT_MIIO_UA": custom}):
            import xiaogpt.xiaogpt as xiaogpt_module

            importlib.reload(xiaogpt_module)
        self.assertEqual(miioservice.UA_MIIO, custom)
        # restore the default for other test modules that import miservice
        miioservice.UA_MIIO = xiaogpt_module.MIIO_UA_IOS_18_5


if __name__ == "__main__":
    unittest.main()
