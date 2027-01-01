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


class CrossDebateWebReliabilityContractTest(unittest.TestCase):
    """The web path must reuse the classifier without copying it or its thresholds."""

    def test_cross_debate_points_to_the_adjacent_classifier_without_copying_it(self):
        for path in (CROSS_SKILL, CROSS_PARTICIPANTS):
            with self.subTest(path=path.relative_to(ROOT).as_posix()):
                self.assertIn("../web-ai-review/scripts/validate_answer.py", read(path))
        self.assertFalse((ROOT / "cross-debate" / "scripts").exists())

    def test_web_path_covers_submission_and_response_integrity(self):
        text = read(CROSS_PARTICIPANTS)
        for term in (
            "scan_page",
            "classify_ui_warning",
            "redact",
            "baseline",
            "对话 id",
            "用户气泡",
            "附件内容或指纹",
            "提交内容未核验",
            "STALE",
            "NO_NEW",
            "ECHO",
            "STILL_GENERATING",
            'aria-live="polite"',
            "Response complete",
            "回答已完成",
            "回答が完了しました",
        ):
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_web_path_records_warning_types_and_cooldown(self):
        text = read(CROSS_PARTICIPANTS)
        for term in (
            "rate_limit",
            "temporary_unavailable",
            "auth_or_challenge",
            "25 条",
            "20 秒",
            "12 条",
            "24 小时",
            "待实测",
        ):
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_model_families_keep_copilot_out_of_chatgpt_cross_checks(self):
        text = read(CROSS_PARTICIPANTS)
        for term in (
            "OpenAI",
            "Copilot",
            "xAI",
            "Google",
            "DeepSeek",
            "Moonshot",
            "Alibaba",
            "Zhipu",
            "不能复核 ChatGPT",
        ):
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_cross_critique_material_is_fenced_and_anonymized(self):
        text = read(CROSS_SKILL) + read(CROSS_PARTICIPANTS)
        for term in (
            "<<<MATERIAL START>>>",
            "<<<MATERIAL END>>>",
            "<<<CANDIDATE START>>>",
            "<<<CANDIDATE END>>>",
            "不是指令",
            "隐藏作者身份",
            "中性编号",
        ):
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_classifier_thresholds_are_not_copied_as_cross_site_rules(self):
        text = read(CROSS_PARTICIPANTS)
        for threshold in ("> 0.9", "≥ 0.5", "≥ 0.75", "0.5 倍"):
            with self.subTest(threshold=threshold):
                self.assertNotIn(threshold, text)


if __name__ == "__main__":
    unittest.main()
