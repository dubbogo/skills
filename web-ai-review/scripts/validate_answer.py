# SPDX-License-Identifier: Apache-2.0
"""Classify what a browser-hosted AI account returned before anyone trusts it.

The module turns the "did this account really answer?" judgement into
mechanical rules. A page read is one of four outcomes:

``ok``           the answer text is new, long enough and not an error banner;
``blocked``      the page or the text shows a rate limit, login, CAPTCHA or
                 outage banner, so the account did not participate at all;
``suspicious``   text exists but may be a stale answer from an earlier
                 conversation, an echo of the prompt, or too short to use;
``empty``        nothing readable was extracted.

Only ``ok`` counts as a completed participant. ``suspicious`` keeps the text
for the record but must not be merged as a complete conclusion. ``blocked``
is recorded as "site-side refusal", which is a different failure from a
timeout and must not be retried on the same site in the same run.

The caller supplies three inputs it can read from the DOM without any site
private API: the current URL, the page title, and the extracted answer text
plus the prompt that was sent. ``scan_page`` is the page-level check to run
before sending; ``classify`` is the text-level check to run after.

Usage as a script (prints a JSON report):

    python validate_answer.py --url https://chat.deepseek.com/a/chat/s/abc \
        --title DeepSeek --prompt-file prompt.txt --answer-file answer.md
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path


# --- Page-level patterns -----------------------------------------------------

PAGE_URL_PATTERNS = [
    (
        re.compile(
            r"/(login|signin|sign-in|auth|captcha|verify|verification|challenge|rate[-_]?limit)/?([?#].*)?$",
            re.I,
        ),
        "URL_RISK",
    ),
    (re.compile(r"captcha|challenge|human.?verif", re.I), "URL_RISK"),
]
PAGE_TITLE_PATTERNS = [
    (re.compile(r"just a moment", re.I), "TITLE_RISK"),
    (re.compile(r"attention required", re.I), "TITLE_RISK"),
    (re.compile(r"access (denied|restricted)", re.I), "TITLE_RISK"),
    (re.compile(r"verify|verification|验证|人机验证", re.I), "TITLE_RISK"),
    (re.compile(r"challenge", re.I), "TITLE_RISK"),
    (re.compile(r"please wait", re.I), "TITLE_RISK"),
]
# DOM selectors that only exist on challenge pages; the caller counts them.
PAGE_DOM_SELECTORS = [
    "#cf-challenge-form",
    '[class*="captcha"]',
    '[id*="challenge"]',
    '[id*="cf-error-details"]',
]

# ChatGPT's turn-scoped completion announcement, per UI language.
RESPONSE_COMPLETE_ANNOUNCEMENTS = ("Response complete", "回答已完成", "回答が完了しました")


# --- Text-level patterns -----------------------------------------------------

GENERAL_ERROR_PATTERNS = [
    re.compile(r"额度|免费.{0,6}(用尽|用完)|限流|配额|quota|rate limit", re.I),
    re.compile(
        r"请稍后再试|服务.{0,6}(不可用|异常)|暂时.{0,4}(不可用|无法)|server (error|unavailable)|network error",
        re.I,
    ),
    re.compile(r"验证码|人机验证|captcha|安全验证", re.I),
    re.compile(r"登录已过期|请重新登录|session expired|sign in to continue|login required", re.I),
    re.compile(r"升级.{0,6}(会员|专业版|付费)|开通.{0,4}(会员|专业版)", re.I),
    re.compile(r"(发生了|出现)(错误|异常)|something went wrong|internal error", re.I),
]

# UI warnings typed by cause; ``[_-]`` is folded to a space first because
# ``\b`` treats ``_`` as a word character and would miss ``cloudflare_challenge``.
UI_RATE_LIMIT = re.compile(
    r"\btoo many requests\b|\bsending too many requests\b|\btoo quickly\b|\btemporarily limited access\b|\bplease wait a few minutes\b|\brate limit(?:ed)?\b|\bslow down\b",
    re.I,
)
UI_TEMPORARY_UNAVAILABLE = re.compile(
    r"\btemporarily unavailable\b|\bsomething went wrong\b|\bfailed to generate\b|\bno response from chatgpt\b|\bcheck your connection\b|\btry again later\b",
    re.I,
)
UI_AUTH_OR_CHALLENGE = re.compile(
    r"\bverify you are human\b|\bunusual activity\b|\bchallenge\b|\blogin required\b|\bsign in\b",
    re.I,
)

STOPWORDS = set(
    "怎么 什么 如何 哪个 哪些 一个 一种 进行 比较 一下 可以 请问 帮我 需要 应该 "
    "考虑 选择 使用 为什么 还是 之间 区别 什么情况".split()
)

MIN_OK_LENGTH = 2
STALE_SIMILARITY = 0.9
ECHO_MIN_LENGTH = 20
# An echo is the whole prompt, so it is about as long as the prompt. A contract
# answer shares the schema's field names with the prompt, and a prompt that
# repeats one answer's text many times shares its bigrams almost entirely; both
# stay far below this length ratio. Measured: schema-sharing answer 0.215,
# prompt repeating the answer 20 times 0.049, restated user bubble 1.000.
ECHO_MIN_LENGTH_RATIO = 0.5
# Similarity is computed on bigram *multisets*, so text repeated inside a long
# prompt cannot inflate it. Measured: restated user bubble 0.590, exact echo
# 1.000, schema-sharing answer 0.180, repeated-input answer 0.049.
ECHO_SIMILARITY = 0.5
# Multiset overlap ignores order, so a short prompt that embeds a JSON example
# can share most of a valid answer's bigrams even when the answer is a distinct
# rearrangement. The ordered ratio requires the whole-prompt sequence: restated
# user bubble 0.951, prompt-with-JSON-example answer 0.508.
ECHO_ORDER_SIMILARITY = 0.75
ORDERED_SIMILARITY_MAX_CHARS = 10_000
ORDERED_SIMILARITY_WINDOW = 1_000
ORDERED_SIMILARITY_WINDOWS = 10
# A site banner is short; a review that merely discusses login or quotas is not.
BANNER_MAX_LENGTH = 400


def _normalize(text: str) -> str:
    return re.sub(r"\s+", "", str(text or "")).lower()


def _bigrams(text: str) -> Counter:
    return Counter(text[i : i + 2] for i in range(len(text) - 1))


def _similarity_ratio(a: str, b: str) -> float:
    """Bigram multiset Jaccard: 0 = unrelated, 1 = the same text."""
    left, right = _bigrams(a), _bigrams(b)
    if not left or not right:
        return 1.0 if a == b else 0.0
    inter = sum((left & right).values())
    union = sum((left | right).values())
    return inter / union if union else 0.0


def _ordered_similarity(a: str, b: str) -> float:
    """Sequence-aware similarity: 0 = unrelated, 1 = the same text in order."""
    if max(len(a), len(b)) > ORDERED_SIMILARITY_MAX_CHARS:
        ratios = []
        for index in range(ORDERED_SIMILARITY_WINDOWS):
            offset = index / (ORDERED_SIMILARITY_WINDOWS - 1)
            left = _window_at(a, offset)
            right = _window_at(b, offset)
            ratios.append(difflib.SequenceMatcher(None, left, right, autojunk=False).ratio())
        return sum(ratios) / len(ratios)
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def _window_at(text: str, offset: float) -> str:
    """Return one bounded window at a relative position in ``text``."""
    if len(text) <= ORDERED_SIMILARITY_WINDOW:
        return text
    start = round((len(text) - ORDERED_SIMILARITY_WINDOW) * offset)
    return text[start : start + ORDERED_SIMILARITY_WINDOW]


def _top_level_alternatives(pattern: str) -> list[str]:
    """Split a regex on alternation bars that are not escaped or grouped."""
    alternatives = []
    start = 0
    depth = 0
    in_class = False
    escaped = False
    for index, character in enumerate(pattern):
        if escaped:
            escaped = False
            continue
        if character == "\\":
            escaped = True
            continue
        if character == "[":
            in_class = True
            continue
        if character == "]" and in_class:
            in_class = False
            continue
        if in_class:
            continue
        if character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
        elif character == "|" and depth == 0:
            alternatives.append(pattern[start:index])
            start = index + 1
    alternatives.append(pattern[start:])
    return alternatives


def _is_anchored(pattern: str) -> bool:
    """True when the pattern can only match at the start of the text.

    The multi-line flag ``m`` is rejected because it turns ``^`` into a
    per-line anchor, which would let the banner pattern match an answer line.
    Every top-level alternative must be anchored, so ``^a|b`` is rejected.
    """
    leading_flags = re.match(r"^(?:\(\?[aiLmsux]+\))*", pattern)
    if leading_flags is None:
        return False
    flags = re.findall(r"\(\?([aiLmsux]+)\)", leading_flags.group(0))
    if any("m" in value for value in flags):
        return False
    body = pattern[leading_flags.end() :]
    return all(
        alternative.startswith("^") or alternative.startswith(r"\A")
        for alternative in _top_level_alternatives(body)
    )


def _is_contract_json(text: str) -> bool:
    """True for a parseable answer in the unified output contract.

    A short valid answer whose finding mentions rate limits or login is not a
    site banner, so banner detection must not claim it.
    """
    stripped = str(text or "").strip()
    if not stripped.startswith("{"):
        return False
    try:
        payload, _ = json.JSONDecoder().raw_decode(stripped)
    except ValueError:
        return False
    return isinstance(payload, dict) and any(
        key in payload for key in ("schema_version", "findings", "status")
    )


def _prompt_overlap(text: str, prompt: str) -> float:
    """Share of the prompt's content words that the answer repeats."""
    words = set()
    for match in re.finditer(r"[A-Za-z]{4,}|[\u4e00-\u9fa5]{2,}", str(prompt or "")):
        word = match.group(0)
        if word not in STOPWORDS:
            words.add(word)
    if not words:
        # No prompt means no overlap, so a banner is still a banner.
        return 0.0
    return sum(1 for word in words if word in text) / len(words)


def is_echo(text: str, prompt: str) -> bool:
    """True when the extracted text is the prompt itself (wrong bubble)."""
    a, b = _normalize(text), _normalize(prompt)
    if not a or not b:
        return False
    if a == b:
        return True
    if len(a) < ECHO_MIN_LENGTH or len(a) < len(b) * ECHO_MIN_LENGTH_RATIO:
        return False
    return (
        _similarity_ratio(a, b) >= ECHO_SIMILARITY
        and _ordered_similarity(a, b) >= ECHO_ORDER_SIMILARITY
    )


def scan_page(url: str, title: str = "", dom_hits: int = 0) -> dict:
    """Page-level check: run before sending and again before reading."""
    for pattern, flag in PAGE_URL_PATTERNS:
        if pattern.search(url or ""):
            return {"status": "blocked", "flags": [flag], "reason": "URL 命中登录/验证/风控特征"}
    for pattern, flag in PAGE_TITLE_PATTERNS:
        if pattern.search(title or ""):
            return {"status": "blocked", "flags": [flag], "reason": "标题命中风控/验证特征"}
    if dom_hits > 0:
        return {
            "status": "blocked",
            "flags": ["DOM_CHALLENGE"],
            "reason": "检测到验证码/挑战框架元素",
        }
    return {"status": "ok", "flags": [], "reason": ""}


def classify(
    text: str,
    baseline: str | None = None,
    prompt: str | None = None,
    no_new_message: bool = False,
    min_length: int = MIN_OK_LENGTH,
    still_generating: str | None = None,
) -> dict:
    r"""Text-level check: run on the extracted answer after generation stops.

    ``baseline`` is the last assistant text that was on the page before the
    prompt was sent; ``still_generating`` is a site-specific regex for the banner
    text that is stable while the answer is not finished (Kimi's search header,
    for example). The pattern must be anchored with ``^`` or ``\A`` (leading
    inline flags such as ``(?i)`` are allowed, but not ``(?m)``): a transition
    banner is rendered before the answer, so the same words inside a finding's
    evidence are not a transition. An unanchored or multi-line pattern is
    rejected rather than silently searching the whole answer body.
    """
    text = str(text or "")
    if not text.strip():
        return {"status": "empty", "flags": ["EMPTY"], "reason": "没有可读文本"}
    if not _is_contract_json(text):
        for pattern in GENERAL_ERROR_PATTERNS:
            if (
                pattern.search(text)
                and len(_normalize(text)) <= BANNER_MAX_LENGTH
                and _prompt_overlap(text, prompt) < 0.5
            ):
                return {
                    "status": "blocked",
                    "flags": ["ERROR_TEXT"],
                    "reason": "文本是错误/额度/登录提示",
                }
    if still_generating and not _is_anchored(still_generating):
        raise ValueError(
            "still_generating must be anchored with '^' or '\\A' (no '(?m)' flag): "
            "a transition banner precedes the answer, and the same words inside a "
            "finding's evidence are not a transition"
        )
    generating_match = re.search(still_generating, text) if still_generating else None
    if generating_match and not text[generating_match.end() :].strip():
        return {
            "status": "empty",
            "flags": ["STILL_GENERATING"],
            "reason": "只有生成中标志，没有可读回答",
        }
    if generating_match:
        return {
            "status": "suspicious",
            "flags": ["STILL_GENERATING"],
            "reason": "文本仍含生成中标志",
        }
    if (
        baseline is not None
        and _similarity_ratio(_normalize(text), _normalize(baseline)) > STALE_SIMILARITY
    ):
        return {"status": "blocked", "flags": ["STALE"], "reason": "文本与发送前的旧回答几乎相同"}
    if no_new_message:
        return {"status": "blocked", "flags": ["NO_NEW"], "reason": "发送后消息数未增加"}
    flags: list[str] = []
    if prompt and is_echo(text, prompt):
        flags.append("ECHO")
    if len(_normalize(text)) < min_length:
        flags.append("TOO_SHORT")
    return {"status": "suspicious" if flags else "ok", "flags": flags, "reason": ""}


def classify_ui_warning(text: str) -> str | None:
    """Type a visible toast/banner/alert by cause, or ``None`` if it is none."""
    normalized = re.sub(r"[_-]+", " ", str(text or ""))
    if UI_RATE_LIMIT.search(normalized):
        return "rate_limit"
    if UI_TEMPORARY_UNAVAILABLE.search(normalized):
        return "temporary_unavailable"
    if UI_AUTH_OR_CHALLENGE.search(normalized):
        return "auth_or_challenge"
    return None


def redact(text: str) -> str:
    """Mask e-mails, ``token=`` assignments and vendor key prefixes."""
    text = re.sub(
        r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
        "[redacted-email]",
        str(text or ""),
        flags=re.I,
    )
    text = re.sub(
        r"\b((?:access|auth|session)[-_ ]?token|token)\s*[:=]\s*[\"']?[^\s\"',;]+",
        r"\1=[redacted]",
        text,
        flags=re.I,
    )
    return re.sub(r"\b(?:sk-(?:ant-|or-)?|xai-)[A-Za-z0-9_-]{8,}\b", "[redacted-token]", text)


def main() -> int:
    """Read the four inputs and print the verdict as JSON."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="current page URL")
    parser.add_argument("--title", default="", help="current page title")
    parser.add_argument(
        "--dom-hits", type=int, default=0, help="count of challenge DOM selectors matched"
    )
    parser.add_argument("--prompt-file", type=Path, help="the prompt that was sent")
    parser.add_argument("--answer-file", type=Path, help="the extracted answer text")
    parser.add_argument("--baseline-file", type=Path, help="last assistant text before sending")
    parser.add_argument(
        "--no-new-message", action="store_true", help="message count did not grow after sending"
    )
    parser.add_argument(
        "--still-generating", help="site regex that matches a stable generating banner"
    )
    args = parser.parse_args()

    page = scan_page(args.url, args.title, args.dom_hits)
    report: dict = {"page": page}
    if page["status"] == "blocked":
        report["answer"] = {
            "status": "blocked",
            "flags": ["PAGE_BLOCKED"],
            "reason": page["reason"],
        }
    else:
        read = lambda p: p.read_text(encoding="utf-8") if p else None  # noqa: E731
        try:
            report["answer"] = classify(
                read(args.answer_file) or "",
                baseline=read(args.baseline_file),
                prompt=read(args.prompt_file),
                no_new_message=args.no_new_message,
                still_generating=args.still_generating,
            )
        except (ValueError, re.error) as error:
            report = {
                "page": page,
                "error": {"type": type(error).__name__, "message": str(error)},
            }
            print(json.dumps(report, indent=2, ensure_ascii=True))
            return 2
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report["answer"]["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
