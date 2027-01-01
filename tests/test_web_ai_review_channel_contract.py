# SPDX-License-Identifier: Apache-2.0
"""Keep the web-ai-review channel contract that the Playwright MCP path relies on."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "web-ai-review" / "SKILL.md"
CHANNELS = ROOT / "web-ai-review" / "references" / "channels.md"
CROSS_SKILL = ROOT / "cross-debate" / "SKILL.md"
CROSS_PARTICIPANTS = ROOT / "cross-debate" / "references" / "web-hosted-participants.md"
AUTHORIZATION = ROOT / "docs" / "authorization.md"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class PlaywrightPersistentProfileContractTest(unittest.TestCase):
    """The persistent profile only works if the directory is pinned and the
    profile is not in-memory; both facts are easy to drop in a later edit."""

    def test_skill_pins_the_profile_directory_and_rejects_isolated(self):
        text = read(SKILL)
        self.assertIn("--user-data-dir", text)
        self.assertIn("ms-playwright-mcp\\web-ai-review", text)
        self.assertIn("--isolated", text)
        self.assertIn("workspace-hash", text)

    def test_channels_reference_explains_why_the_default_directory_is_not_enough(self):
        text = read(CHANNELS)
        self.assertIn("workspace-hash", text)
        self.assertIn("--isolated", text)
        self.assertIn("--user-data-dir", text)
        self.assertIn("browser access host is unavailable", text)
        self.assertIn("改完配置必须新开会话", text)
        self.assertIn("`orca computer`", text)
        self.assertIn("用户日常 profile", text)
        self.assertIn("懒启动", text)
        self.assertIn("browser_navigate", text)

    def test_extension_channel_is_tried_before_the_playwright_profile(self):
        for path in (SKILL, CHANNELS, CROSS_SKILL, CROSS_PARTICIPANTS):
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                text = read(path)
                self.assertIn("extension", text)
                self.assertIn("Playwright MCP", text)
                self.assertLess(
                    text.index("extension"),
                    text.index("Playwright MCP"),
                    "extension 通道必须先于 Playwright MCP 出现，顺序不能反过来",
                )

    def test_login_is_done_by_the_user_and_credentials_are_never_read(self):
        text = read(SKILL) + read(CHANNELS) + read(AUTHORIZATION)
        self.assertIn("不读取、不填写", text)
        self.assertIn("手动登录", text)


if __name__ == "__main__":
    unittest.main()
