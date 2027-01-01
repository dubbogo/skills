# SPDX-License-Identifier: Apache-2.0
"""Exercise web-ai-review's answer classifier with the failure shapes it must catch."""

import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPOSITORY = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY / "web-ai-review" / "scripts" / "validate_answer.py"


def load_module():
    spec = importlib.util.spec_from_file_location("validate_answer", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ScanPageTest(unittest.TestCase):
    def setUp(self):
        self.module = load_module()

    def test_a_normal_conversation_url_passes(self):
        verdict = self.module.scan_page("https://chat.deepseek.com/a/chat/s/abc", "DeepSeek")
        self.assertEqual("ok", verdict["status"])
        self.assertEqual([], verdict["flags"])

    def test_login_and_challenge_urls_are_blocked(self):
        for url in (
            "https://chatgpt.com/auth/login",
            "https://grok.com/signin?next=/",
            "https://chat.deepseek.com/rate-limit",
        ):
            with self.subTest(url=url):
                verdict = self.module.scan_page(url, "anything")
                self.assertEqual("blocked", verdict["status"])
                self.assertIn("URL_RISK", verdict["flags"])

    def test_cloudflare_title_is_blocked_even_for_a_long_page(self):
        verdict = self.module.scan_page("https://www.kimi.com/", "Just a moment...")
        self.assertEqual("blocked", verdict["status"])
        self.assertIn("TITLE_RISK", verdict["flags"])

    def test_challenge_dom_hits_are_blocked(self):
        verdict = self.module.scan_page("https://www.qianwen.com/", "通义", dom_hits=1)
        self.assertEqual("blocked", verdict["status"])
        self.assertIn("DOM_CHALLENGE", verdict["flags"])


class ClassifyTest(unittest.TestCase):
    def setUp(self):
        self.module = load_module()
        self.prompt = (
            "【执行方式约束】这是一道纯文本阅读题。以下是 PR #204 的一段 unified diff。"
            "请评审这段 diff，只指出真实缺陷。正文开始处先按统一输出契约输出 JSON。"
        )

    def classify(self, text, **options):
        return self.module.classify(text, prompt=self.prompt, **options)

    def test_a_contract_json_answer_is_ok(self):
        answer = '{"schema_version": 1, "head": "85f9443", "findings": [], "status": "complete"}'
        self.assertEqual("ok", self.classify(answer)["status"])

    def test_empty_text_is_empty_not_blocked(self):
        self.assertEqual("empty", self.classify("   \n")["status"])

    def test_quota_and_login_banners_are_blocked(self):
        for text in (
            "您的免费额度已用尽，请升级会员后继续。",
            "登录已过期，请重新登录",
            "Something went wrong. Please try again later.",
        ):
            with self.subTest(text=text):
                verdict = self.classify(text)
                self.assertEqual("blocked", verdict["status"])
                self.assertIn("ERROR_TEXT", verdict["flags"])

    def test_an_answer_that_discusses_login_is_not_blocked(self):
        """An answer that reviews a login-related diff repeats the prompt's words."""
        prompt = self.prompt + "本次评审的不变量：登录后 session 必须刷新。"
        verdict = self.module.classify(
            "这条 diff 修改了登录流程的 session 校验，刷新逻辑缺失。",
            prompt=prompt,
        )
        self.assertNotEqual("blocked", verdict["status"])

    def test_a_banner_is_blocked_even_when_no_prompt_was_supplied(self):
        """Without a prompt there are no content words to overlap with."""
        verdict = self.module.classify("Something went wrong. Please try again later.", prompt=None)
        self.assertEqual("blocked", verdict["status"])
        self.assertIn("ERROR_TEXT", verdict["flags"])

    def test_a_long_review_that_mentions_quota_is_not_blocked(self):
        """A full review is longer than any banner, so the length gate keeps it."""
        verdict = self.classify(
            '{"schema_version": 1, "findings": [{"id": "qwen-1", "trigger": "额度耗尽时", '
            '"evidence": "' + "很长的证据文本" * 120 + '"}], "status": "complete"}'
        )
        self.assertNotEqual("blocked", verdict["status"])

    def test_a_short_contract_json_about_rate_limits_is_not_a_banner(self):
        """A one-finding answer that mentions rate limits is still a valid answer."""
        answer = (
            '{"schema_version": 1, "head": "4226773", "findings": [{"id": "deepseek-1", '
            '"location": "foo.py:2", "trigger": "未处理限流", "impact": "触发限流后请求失败", '
            '"evidence": "缺少限流分支", "fix_direction": "加限流保护", "confidence": "confirmed"}], '
            '"status": "complete"}'
        )
        verdict = self.module.classify(answer, prompt=self.prompt)
        self.assertEqual("ok", verdict["status"])
        self.assertEqual([], verdict["flags"])

    def test_a_contract_json_object_followed_by_explanation_is_not_a_banner(self):
        answer = (
            '{"schema_version": 1, "findings": [{"id": "deepseek-1", '
            '"evidence": "缺少限流分支"}], "status": "complete"}\n'
            "说明：以上是本片的唯一缺陷。"
        )
        verdict = self.classify(answer)
        self.assertEqual("ok", verdict["status"])
        self.assertEqual([], verdict["flags"])

    def test_a_real_banner_is_still_blocked_next_to_a_contract_answer(self):
        verdict = self.module.classify(
            "Something went wrong. Please try again later.", prompt=self.prompt
        )
        self.assertEqual("blocked", verdict["status"])
        self.assertIn("ERROR_TEXT", verdict["flags"])

    def test_the_old_answer_left_on_the_page_is_stale(self):
        old = '{"schema_version": 1, "findings": [{"id": "deepseek-1"}], "status": "complete"}'
        verdict = self.classify(old.replace("deepseek-1", "deepseek-1 "), baseline=old)
        self.assertEqual("blocked", verdict["status"])
        self.assertIn("STALE", verdict["flags"])

    def test_a_new_answer_is_not_stale(self):
        old = '{"schema_version": 1, "findings": [], "status": "complete"}'
        new = '{"schema_version": 1, "findings": [{"id": "kimi-1", "location": "a.rs:3"}], "status": "complete"}'
        self.assertNotIn("STALE", self.classify(new, baseline=old)["flags"])

    def test_reading_the_user_bubble_is_an_echo(self):
        verdict = self.classify(self.prompt)
        self.assertEqual("suspicious", verdict["status"])
        self.assertIn("ECHO", verdict["flags"])

    def test_a_restated_prompt_with_minor_formatting_is_still_an_echo(self):
        reformatted = self.prompt.replace("。", ".\n").replace(" ", "  ")
        self.assertIn("ECHO", self.classify(reformatted)["flags"])

    def test_a_contract_json_answer_that_repeats_the_schema_is_not_an_echo(self):
        """The prompt carries the JSON schema; the answer shares its field names."""
        schema = (
            '{"schema_version": 1, "head": "<exact SHA>", "findings": [{"id": "<通道名-序号>", '
            '"location": "文件路径:行号", "trigger": "触发条件", "impact": "实际影响", '
            '"evidence": "证据", "fix_direction": "修正方向", "confidence": "confirmed | uncertain"}], '
            '"status": "complete | partial | timeout"}'
        )
        prompt = self.prompt + "\n统一输出契约：\n" + schema + "\n<diff 原文>"
        answer = '{"schema_version": 1, "head": "85f9443", "findings": [], "status": "complete"}'
        verdict = self.module.classify(answer, prompt=prompt)
        self.assertEqual("ok", verdict["status"])
        self.assertEqual([], verdict["flags"])

    def test_long_ordered_similarity_uses_bounded_windows(self):
        prompt = "review this diff\n" + ("context line\n" * 5000)
        answer = prompt.replace("review", "Review", 1)
        with mock.patch.object(
            self.module.difflib, "SequenceMatcher", wraps=self.module.difflib.SequenceMatcher
        ) as matcher:
            ratio = self.module._ordered_similarity(answer, prompt)
        self.assertGreaterEqual(ratio, self.module.ECHO_ORDER_SIMILARITY)
        self.assertEqual(self.module.ORDERED_SIMILARITY_WINDOWS, matcher.call_count)
        for call in matcher.call_args_list:
            self.assertLessEqual(len(call.args[1]), self.module.ORDERED_SIMILARITY_WINDOW)
            self.assertLessEqual(len(call.args[2]), self.module.ORDERED_SIMILARITY_WINDOW)

    def test_a_genuine_user_bubble_is_still_an_echo_against_a_long_prompt(self):
        """The real bubble is the whole prompt, so it is never much shorter than it."""
        prompt = self.prompt + ("\ndiff 行。" * 30)
        self.assertIn("ECHO", self.module.classify(prompt, prompt=prompt)["flags"])

    def test_a_prompt_that_repeats_the_answer_many_times_is_not_an_echo(self):
        """Set-based bigrams ignored repetition; the multiset and length gates do not."""
        answer = '{"schema_version": 1, "head": "85f9443", "findings": [], "status": "complete"}'
        prompt = "Review this JSON diff: " + (answer + "\n") * 20
        verdict = self.module.classify(answer, prompt=prompt)
        self.assertEqual("ok", verdict["status"])
        self.assertEqual([], verdict["flags"])

    def test_a_contract_answer_next_to_a_prompt_json_example_is_not_an_echo(self):
        """A short prompt embedding a JSON example shares bigrams but not the sequence."""
        prompt = (
            "Review diff: -hello world +Hello world\n"
            'Return JSON: {"status":"complete","findings":[],"head":'
            '"d1b226ff1825f08a0a45e42359198519198e023c","schema_version":1}'
        )
        answer = (
            '{"schema_version":1,"head":"d1b226ff1825f08a0a45e42359198519198e023c",'
            '"findings":[],"status":"complete"}'
        )
        verdict = self.module.classify(answer, prompt=prompt)
        self.assertEqual("ok", verdict["status"])
        self.assertEqual([], verdict["flags"])

    def test_no_new_message_is_blocked(self):
        verdict = self.classify(
            '{"schema_version": 1, "findings": [], "status": "complete"}', no_new_message=True
        )
        self.assertEqual("blocked", verdict["status"])
        self.assertIn("NO_NEW", verdict["flags"])

    def test_a_stable_generating_banner_is_suspicious(self):
        text = "正在搜索\n找到 12 个结果\n" + "partial answer text"
        verdict = self.classify(text, still_generating=r"^(正在搜索|运行 Python 代码|执行 Python)")
        self.assertEqual("suspicious", verdict["status"])
        self.assertIn("STILL_GENERATING", verdict["flags"])

    def test_a_generating_banner_without_answer_text_is_empty(self):
        verdict = self.classify("正在搜索", still_generating=r"^(正在搜索|运行 Python 代码)")
        self.assertEqual("empty", verdict["status"])
        self.assertEqual(["STILL_GENERATING"], verdict["flags"])

    def test_an_unanchored_generating_pattern_is_rejected(self):
        """An unanchored pattern would search the answer body, not the banner."""
        with self.assertRaises(ValueError) as caught:
            self.classify("正在搜索", still_generating=r"正在搜索")
        self.assertIn("anchored", str(caught.exception))

    def test_every_top_level_generating_alternative_must_be_anchored(self):
        text = (
            '{"schema_version": 1, "findings": [{"id": "kimi-1", "evidence": '
            '"执行 Python 代码时参数为空"}], "status": "complete"}'
        )
        with self.assertRaises(ValueError):
            self.classify(text, still_generating=r"^正在搜索|执行 Python")
        verdict = self.classify(text, still_generating=r"^(正在搜索|执行 Python)")
        self.assertEqual("ok", verdict["status"])

    def test_anchored_generating_patterns_allow_inline_flags_and_start_escape(self):
        cases = {
            r"(?i)^(正在搜索|searching)": "正在搜索\n找到 12 个结果\npartial",
            r"(?i)^searching": "Searching\npartial answer",
            r"\A正在搜索": "正在搜索\npartial answer",
            r"(?i)\A搜索": "搜索中\npartial answer",
        }
        for pattern, text in cases.items():
            with self.subTest(pattern=pattern):
                verdict = self.classify(text, still_generating=pattern)
                self.assertEqual("suspicious", verdict["status"])
                self.assertIn("STILL_GENERATING", verdict["flags"])

    def test_a_multiline_generating_pattern_is_rejected(self):
        """(?m) makes ^ match every line, so it could hit the completed answer body."""
        text = (
            '{"schema_version": 1, "findings": [], "status": "complete"}'
            "\nSearching in the answer body"
        )
        with self.assertRaises(ValueError) as caught:
            self.classify(text, still_generating=r"(?im)^searching")
        self.assertIn("anchored", str(caught.exception))
        verdict = self.classify(text, still_generating=r"(?i)^searching")
        self.assertEqual("ok", verdict["status"])
        self.assertEqual([], verdict["flags"])

    def test_generating_words_inside_a_completed_review_body_are_not_a_banner(self):
        """The banner is at the start of the text; the same words inside evidence are not."""
        text = (
            '{"schema_version": 1, "findings": [{"id": "kimi-1", "evidence": '
            '"执行 Python 代码时参数为空"}], "status": "complete"}'
        )
        verdict = self.classify(text, still_generating=r"^(正在搜索|运行 Python 代码|执行 Python)")
        self.assertEqual("ok", verdict["status"])

    def test_too_short_is_suspicious_but_kept(self):
        verdict = self.module.classify("无", prompt=None)
        self.assertEqual("suspicious", verdict["status"])
        self.assertIn("TOO_SHORT", verdict["flags"])


class UiWarningTest(unittest.TestCase):
    def setUp(self):
        self.module = load_module()

    def test_warning_types(self):
        cases = {
            "Too many requests. Please wait a few minutes.": "rate_limit",
            "You've hit the rate limit. Slow down.": "rate_limit",
            "Temporarily unavailable, try again later": "temporary_unavailable",
            "Something went wrong": "temporary_unavailable",
            "Verify you are human": "auth_or_challenge",
            "cloudflare_challenge": "auth_or_challenge",
            "An ordinary answer about rate limits in the code": None,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(expected, self.module.classify_ui_warning(text))

    def test_redaction_masks_secrets_before_logging(self):
        text = "contact me at someone@example.com token=abc123def456 sk-ant-abcdefgh12345678"
        redacted = self.module.redact(text)
        self.assertNotIn("someone@example.com", redacted)
        self.assertNotIn("abc123def456", redacted)
        self.assertNotIn("sk-ant-abcdefgh12345678", redacted)
        self.assertIn("[redacted-email]", redacted)
        self.assertIn("token=[redacted]", redacted)
        self.assertIn("[redacted-token]", redacted)


class CommandLineTest(unittest.TestCase):
    def setUp(self):
        self.module = load_module()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)

    def write(self, name, text):
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return path

    def run_main(self, *arguments):
        stream = io.StringIO()
        with (
            mock.patch.object(sys, "argv", ["validate_answer.py", *arguments]),
            mock.patch.object(sys, "stdout", stream),
        ):
            status = self.module.main()
        return status, json.loads(stream.getvalue())

    def test_ok_answer_exits_zero(self):
        answer = self.write(
            "answer.md", '{"schema_version": 1, "findings": [], "status": "complete"}'
        )
        prompt = self.write("prompt.txt", "请评审这段 diff")
        status, report = self.run_main(
            "--url",
            "https://chatglm.cn/chat/general/xyz",
            "--title",
            "ChatGLM",
            "--prompt-file",
            str(prompt),
            "--answer-file",
            str(answer),
        )
        self.assertEqual(0, status)
        self.assertEqual("ok", report["answer"]["status"])

    def test_blocked_page_exits_one_without_reading_the_answer(self):
        status, report = self.run_main(
            "--url", "https://chatgpt.com/auth/login", "--title", "ChatGPT"
        )
        self.assertEqual(1, status)
        self.assertEqual("blocked", report["page"]["status"])
        self.assertEqual("blocked", report["answer"]["status"])
        self.assertIn("PAGE_BLOCKED", report["answer"]["flags"])

    def test_an_unanchored_generating_pattern_reports_json_error_with_exit_two(self):
        answer = self.write("answer.md", "正在搜索\npartial answer")
        status, report = self.run_main(
            "--url",
            "https://chat.deepseek.com/a/chat/s/abc",
            "--answer-file",
            str(answer),
            "--still-generating",
            "正在搜索",
        )
        self.assertEqual(2, status)
        self.assertEqual("ValueError", report["error"]["type"])
        self.assertIn("anchored", report["error"]["message"])


if __name__ == "__main__":
    unittest.main()
