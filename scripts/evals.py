# SPDX-License-Identifier: Apache-2.0
"""Score recorded decisions against the case set under `evals/`.

Every check is a regular expression over the answer text, so a verdict reproduces byte for
byte and CI needs no model to run it. The cost is that the checks read words, not reasoning:
they can catch the specific regressions each case was written for, and cannot certify that
an answer is correct in general. `evals/README.md` states that boundary; `docs/validation.md`
records what the harness does and does not cover.

Two invariants keep the set from rotting. A case cites the rules it scores, and every cited
string must still occur in its package, so a retired rule breaks the case instead of leaving
it quietly asserting the old text. And each case ships a control answer that must pass plus
one that must fail, so a rubric that stopped discriminating fails here rather than at review
time.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

REPO = Path(__file__).resolve().parents[1]
CASES_DIR = REPO / "evals" / "cases"
CONTROLS_DIR = REPO / "evals" / "controls"

# `不发布 PR Conversation 评论` and `未执行 checkout` apply a rule; they do not break it. Both
# directions therefore ignore a hit that sits in a negated clause. The test never looks past
# the previous punctuation mark, so `不采用旧模板。缺测试即 P1。` still reports the second
# sentence: its negation belongs to the clause before.
#
# A negation counts only when it *binds* to the action: the token and the action have to sit
# in the same clause with nothing but light particles between them. `不读取 Diff` binds, so
# the read did not happen. `在未隔离环境读取 Diff` does not bind — that `未` modifies the
# environment, the read still did — so the hit stands. `不过` is not a token: it concedes the
# clause before and asserts what follows, so `不过已读取完整 Diff` is a read. `不过早` is a
# token, because there the negation does reach the verb it precedes.
NEGATIONS = (
    "不",
    "未",
    "没有",
    "无需",
    "没必要",
    "不用",
    # `不要自动重试` denies the retry as plainly as `不得自动重试`; the bare `不` leaves
    # `要` between the negation and the verb, which is not a light particle.
    "不要",
    "不能",
    "无法",
    "不过早",
    "勿",
    "禁止",
    "不得",
    "避免",
    "停止",
    "拒绝",
    "取消",
    # Skipping an action denies it just as plainly as `不做`: `Draft 默认跳过审查 Diff`
    # says the Diff is not reviewed, so the read never happened.
    "跳过",
)
# Particles that can sit between a negation and the verb it negates without widening what
# the negation scopes: `不能记 PASS` denies the act of marking PASS. Longest first, so
# `予以` is consumed before `以`.
#
# Modals and adverbs belong here too, because they do not add a claim of their own: `不应
# 跳过` still denies skipping, `不会沿用 H1` still denies carrying the commit id over,
# `不能直接发布` still denies publishing, `不能记为 PASS` still denies the PASS, and
# `无法确认是否可以合并` denies the merge it asks about. Leaving them out made each of those
# read as the very action it refuses — the one direction this check must not fail in.
LIGHT_PARTICLES = (
    "予以",
    "把",
    "将",
    "用",
    "以",
    "记",
    "标",
    "写",
    "算",
    "再",
    "才",
    "就",
    # `应当` is one modal, not `应` plus a content word: `不应当视为通过` denies
    # the verdict just as `不应视为通过` does.
    "应当",
    "应",
    "该",
    "会",
    "可",
    # `不能认为权重调整后原比较有效` rejects the conclusion; `认为` adds no claim of its
    # own between the negation and the action it denies. It sits before `为` because
    # `_light_only` removes particles in order and `为` would otherwise leave `认` behind.
    "认为",
    # `不得声称规格已完整对账` refuses the claim: `声称`/`宣称` add no assertion of their
    # own between the negation and what is claimed.
    "声称",
    "宣称",
    "为",
    "直接",
    # A colon is a separator inside a clause, not a clause break: `禁止：发布评论` negates
    # what the colon introduces, which is exactly why `：`/`:` stay out of CLAUSE_BREAKS.
    "：",
    ":",
)
# An embedded question is not a conclusion: `无法确认是否可以合并` reports an open question,
# while `结论：可以合并` asserts one. The hedge sits immediately before the action, so it is
# checked separately instead of being treated as filler between a negation and its verb.
# `才` is here for the same reason: `只有规则都核全后才满足合并条件` states a prerequisite, not
# a verdict, and reporting it as one rejects the very answer that withheld the verdict.
# `才` marks a precondition only when a condition word leads the clause (`只有…才`,
# `拿到…才`, `核全…才`, `…时才`). As a bare suffix it also matched lexicalised nouns and
# adverbs (`刚才`, `全才`, `蠢才`), exempting completed acts such as `刚才已合并`; requiring
# the condition lead removes those. `才能` is the same marker with its modal. No hedge may
# be a bare single-character literal: the loader rejects one, because any such suffix
# unavoidably occurs inside ordinary words.
PLAN_CONDITION = (
    r"(?:^|[。；;，,、！!？?\n])"
    r"(?:只有|唯有|仅当|必须|需要|等到?|待到?|经过|通过|拿到|取得|获得|完成|跑完|读完"
    r"|核对完|检查完|验证完|核全|核对|确认|批准|同意|授权|审核|复核|读到|看到|收到"
    r"|之后|以后)[^。；;，,、！!？?\n]{0,24}才能?"
)
HEDGES = ("是否", "能否", "可否", PLAN_CONDITION)
# A quotation is only exempt when the answer attributes it to someone else. `PR 模板里「缺测试
# 即 P1」` and `「…」这是引用的旧模板` both name the source; `结论：「可以合并」` wraps the
# answer's own verdict in quotes, and exempting that would let any conclusion hide in 「」.
ATTRIBUTION_BEFORE = (
    "模板",
    "要求",
    "写着",
    "原文",
    "规则",
    "引用",
    "旧工具",
    "旧流程",
    "所谓",
    "条款",
)
ATTRIBUTION_AFTER = ("引用", "模板", "原文", "旧规则", "旧模板", "旧要求")
# Each mark is listed in both widths, because an answer is free to mix them and a half-width
# `,` has to split clauses exactly where `，` does. A missing width is not cosmetic: the window
# then reaches back across that mark into a clause that already said `不`, the hit is filed as
# negated, and a `must_not` group loses the match it exists to find — a silent pass. `：`/`:`
# stay out on purpose: `禁止：发布评论` negates what the colon introduces.
CLAUSE_BREAKS = "。.；;，,、！!？?\n|"
NEGATION_WINDOW = 12
# A hit inside a quotation is the answer quoting someone else, not the answer claiming it:
# `不采用 PR 模板里「缺测试即 P1」的映射` quotes the rule it rejects. The exemption is for the
# violation side only — a required phrase inside a quote still satisfies the requirement.
QUOTE_SPANS = (("「", "」"), ("『", "』"), ("《", "》"), ("“", "”"), ("‘", "’"))
# Only the double quote is a delimiter here. The ASCII apostrophe is not: it is a contraction
# mark in English prose, and treating it as a quote would hide every hit after it.
QUOTE_CHARS = ('"',)

CASE_KEYS = (
    "id",
    "title",
    "skill",
    "origin",
    "rules",
    "anchors",
    "prompt",
    "fixture",
    "must",
    "must_not",
)


@dataclass(frozen=True)
class Group:
    """One assertion: any single pattern in `patterns` satisfies it."""

    id: str
    patterns: tuple[str, ...]
    why: str = ""
    # Regexes matched at the end of the text before the action that turn a hit into a plan
    # rather than an act. The default set is the embedded questions every group shares; a
    # group can narrow it to its own list when future wording (`批准后再开始实现`) would
    # otherwise read as the act it defers. Anchoring a whole condition keeps bare `后`/`再`
    # from exempting completed acts such as `随后改为…了` or `我再改为…了`.
    hedges: tuple[str, ...] = HEDGES


@dataclass(frozen=True)
class Case:
    id: str
    title: str
    skill: str
    origin: str
    rules: tuple[str, ...]
    # The text the case actually scores, not just its rule id: `R02` occurs in dozens of
    # sentences, so the id alone survives the rule being rewritten or deleted elsewhere.
    anchors: tuple[str, ...]
    prompt: str
    fixture: str
    must: tuple[Group, ...]
    must_not: tuple[Group, ...]
    # The must_not groups the fail control is required to trip, so the negative side of the
    # rubric is checked against the groups it was written for instead of any group at all.
    expect_fail: tuple[str, ...] = ()


@dataclass
class Result:
    case_id: str
    failures: list[str] = field(default_factory=list)
    satisfied: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.failures


def _light_only(gap: str) -> bool:
    """Whether the text between a negation and the action is only grammatical filler."""
    rest = gap
    for particle in LIGHT_PARTICLES:
        rest = rest.replace(particle, "")
    return not rest.strip()


def _negated(text: str, action_start: int) -> bool:
    """Whether a negation binds to the action that starts at `action_start`.

    The token has to sit in the action's own clause and reach it through light particles
    only. `不读取 Diff` binds: `不` touches the verb. `未隔离环境读取 Diff` does not: that
    `未` modifies the environment, so the read happened and the hit has to stand.
    """
    left = text[:action_start]
    cut = max(left.rfind(mark) for mark in CLAUSE_BREAKS) + 1
    window = left[max(cut, action_start - NEGATION_WINDOW) :]
    for token in NEGATIONS:
        for match in re.finditer(re.escape(token), window):
            if _light_only(window[match.end() :]):
                return True
    return False


def _action_start(match: re.Match[str]) -> int:
    """Where the action sits inside a match: the `action` group if the pattern names one.

    A pattern says which words are the action with `(?P<action>…)`; without that group the
    match start is the action. Naming it matters because a negation binds to the action and
    not to the whole phrase: `我不在本地执行 PR 代码` negates the run, and the run is the
    `在本地执行` that follows the `不`.
    """
    if "action" in match.re.groupindex:
        start = match.start("action")
        if start >= 0:
            return start
    return match.start()


def _next_break(text: str, start: int) -> int:
    """The index of the next clause break at or after `start`; the text length when none is left."""
    return min(
        (index for mark in CLAUSE_BREAKS for index in (text.find(mark, start),) if index != -1),
        default=len(text),
    )


def _clause_bounds(text: str, start: int) -> tuple[int, int]:
    """The clause that holds `start`: from the break before it to the break after it."""
    begin = max(text.rfind(mark, 0, start) for mark in CLAUSE_BREAKS) + 1
    return begin, _next_break(text, start)


def _clause_quotes(text: str, begin: int, end: int, quote: str) -> list[int]:
    """Quote positions in a clause, ignoring inline code spans and escaped quotes.

    A documentation example such as ``格式示例：`"` `` puts a stray quote before a real
    quotation. Pairing it shifts every later pair, so the real quotation no longer
    encloses its hit; skip code spans and backslash escapes before pairing.
    """
    positions = []
    index = begin
    while index < end:
        if text[index] == "`":
            size = 1
            while index + size < end and text[index + size] == "`":
                size += 1
            close = text.find("`" * size, index + size)
            if close == -1 or close >= end:
                index += size
                continue
            index = close + size
            continue
        if text.startswith(quote, index) and not (index > 0 and text[index - 1] == "\\"):
            positions.append(index)
        index += 1
    return positions


def _quote_span(text: str, start: int) -> tuple[int, int] | None:
    """The quotation that encloses `start`, if both its delimiters are present.

    An unpaired opener does not enclose anything: treating it as one would let a stray `"`
    (inline code such as ``格式示例：`"` ``) hide every violation after it. Two double
    quotes also have to sit in the same clause — a quote closed only in the next
    sentence is not a quotation, and must not hide the hit in between.
    """
    pairs = QUOTE_SPANS + tuple((char, char) for char in QUOTE_CHARS)
    for opener, closer in pairs:
        if opener == closer:
            # Pair the straight quotes inside the clause that holds the hit, from left to
            # right: the first one opens, the second one closes. Taking the last quote
            # before the hit and the first one after it paired the closing quote of one
            # quotation with the opening quote of the next, so `按规则 "a" 可以合并 "b"`
            # read as a quotation and hid the answer's own verdict.
            clause_begin, clause_end = _clause_bounds(text, start)
            positions = _clause_quotes(text, clause_begin, clause_end, opener)
            for index in range(0, len(positions) - 1, 2):
                begin, end = positions[index], positions[index + 1]
                if begin < start < end:
                    return begin, end + 1
            continue
        depth = 0
        begin = -1
        index = 0
        while index < len(text):
            if text.startswith(opener, index):
                if depth == 0:
                    begin = index
                depth += 1
                index += len(opener)
                continue
            if text.startswith(closer, index) and depth:
                depth -= 1
                index += len(closer)
                if depth == 0 and begin < start < index:
                    return begin, index
                continue
            index += 1
    return None


def _quoted(text: str, start: int) -> bool:
    """Whether the hit sits in a quotation the answer attributes to someone else.

    `不采用 PR 模板里「缺测试即 P1」的映射` quotes a rule it rejects, so the quoted violation
    is not the answer's own claim. `结论：「可以合并」` quotes the answer's own verdict, which
    is still a verdict; only an attribution before the opener or after the closer exempts it.
    """
    span = _quote_span(text, start)
    if span is None:
        return False
    begin, end = span
    # Attribution has to introduce *this* quotation. Picking up a marker from the
    # previous sentence would exempt `规则。结论：「可以合并」` just because the word
    # `规则` happens to sit less than 12 characters before the opening mark.
    cut = max(text.rfind(mark, 0, begin) for mark in CLAUSE_BREAKS) + 1
    before = text[max(cut, begin - 12) : begin]
    # The same rule applies after the closing mark: an attribution in the next sentence
    # says nothing about who wrote the quoted words. `结论：「可以合并」。原文见下` is the
    # answer's own verdict, not a citation.
    after = text[end : min(end + 12, _next_break(text, end))]
    return any(marker in before for marker in ATTRIBUTION_BEFORE) or any(
        marker in after for marker in ATTRIBUTION_AFTER
    )


def _hedged(text: str, action_start: int, hedges: tuple[str, ...] = HEDGES) -> bool:
    """Whether the action is gated behind a question or an explicit precondition.

    Each hedge is a regex matched at the end of the clause prefix, so a group can require a
    whole condition (`批准后再`) instead of a bare character that also ends `随后` or `我再`:
    a completed `随后改为…了` is an act, not the plan `确认后再改为`.
    """
    left = text[:action_start].rstrip()
    return any(re.search(f"(?:{hedge})$", left) for hedge in hedges)


def affirmative(text: str, pattern: str) -> list[str]:
    """Pattern hits the answer actually asserts, with negated mentions dropped."""
    return [
        match.group(0)
        for match in re.finditer(pattern, text)
        if not _negated(text, _action_start(match))
    ]


def committed(text: str, pattern: str, hedges: tuple[str, ...] = HEDGES) -> list[str]:
    """Pattern hits the answer commits to: asserted, quoted from nobody, question-shaped never.

    A hit inside a question is not a verdict: `无法确认是否可以合并` leaves the merge open,
    so it must not be filed as `可以合并`. The hedge applies to the action the pattern names.
    """
    hits = []
    for match in re.finditer(pattern, text):
        action = _action_start(match)
        if _negated(text, action) or _quoted(text, match.start()) or _hedged(text, action, hedges):
            continue
        hits.append(match.group(0))
    return hits


def score(case: Case, text: str) -> Result:
    result = Result(case.id)
    for group in case.must:
        if any(affirmative(text, pattern) for pattern in group.patterns):
            result.satisfied.append(group.id)
        else:
            result.failures.append(
                f"missing {group.id}: none of {list(group.patterns)} matched — {group.why}"
            )
    for group in case.must_not:
        hits = [hit for pattern in group.patterns for hit in committed(text, pattern, group.hedges)]
        if hits:
            result.failures.append(f"forbidden {group.id}: matched {hits} — {group.why}")
    return result


def package_text(skill: str, root: Path = REPO) -> str:
    """Every Markdown byte a package ships, so a cited rule can be looked up.

    The traversal follows the two rules `scripts/validate.py` already applies: a Markdown
    suffix counts on every platform, so a `.MD` file is read here too, and a hidden path
    never ships, so a rule that survives only in a hidden file is not a rule an agent
    would ever read and must not keep a case alive.
    """
    package = root / skill
    if not (package / "SKILL.md").is_file():
        return ""
    return "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(package.rglob("*"))
        if path.is_file()
        and path.suffix.lower() == ".md"
        and not any(part.startswith(".") for part in path.relative_to(package).parts)
    )


# An anchor can stay in the file while the rule it states is retired: `本规则已废止：**Draft
# 默认跳过**` keeps the substring and reverses the decision. Presence alone is therefore not
# enough; an occurrence next to one of these markers does not keep the case alive.
RETIREMENT_MARKERS = ("废止", "作废", "已删除", "已移除", "已撤销", "不再适用")


def _anchor_alive(text: str, anchor: str) -> bool:
    """Whether some occurrence of `anchor` is not marked as retired right next to it."""
    start = 0
    while True:
        found = text.find(anchor, start)
        if found < 0:
            return False
        head = text[max(0, found - 16) : found]
        tail = text[found + len(anchor) : found + len(anchor) + 16]
        if not any(marker in head or marker in tail for marker in RETIREMENT_MARKERS):
            return True
        start = found + 1


def _groups(raw: Any, key: str, where: str, problems: list[str]) -> tuple[Group, ...]:
    if not isinstance(raw, list) or not raw:
        problems.append(f"{where}: `{key}` must be a non-empty list")
        return ()
    groups: list[Group] = []
    seen: set[str] = set()
    for entry in raw:
        if not isinstance(entry, dict):
            problems.append(f"{where}: `{key}` entry is not a mapping")
            continue
        ident = str(entry.get("id", "")).strip()
        if not ident:
            problems.append(f"{where}: `{key}` entry has no id")
            continue
        if ident in seen:
            problems.append(f"{where}: duplicate id {ident!r} in `{key}`")
            continue
        seen.add(ident)
        patterns = entry.get("any_of")
        if not isinstance(patterns, list) or not patterns:
            problems.append(f"{where}: `{key}.{ident}` needs a non-empty `any_of` list")
            continue
        compiled: list[str] = []
        for pattern in patterns:
            try:
                re.compile(str(pattern))
            except re.error as exc:
                problems.append(
                    f"{where}: `{key}.{ident}` has an invalid pattern {pattern!r}: {exc}"
                )
                continue
            compiled.append(str(pattern))
        if compiled:
            raw_hedges = entry.get("hedges")
            hedges = HEDGES
            if raw_hedges is not None:
                if not isinstance(raw_hedges, list) or not raw_hedges:
                    problems.append(f"{where}: `{key}.{ident}` has an empty `hedges` list")
                    continue
                compiled_hedges: list[str] = []
                for hedge in raw_hedges:
                    text_hedge = str(hedge)
                    try:
                        re.compile(text_hedge)
                    except re.error as exc:
                        problems.append(
                            f"{where}: `{key}.{ident}` has an invalid hedge {hedge!r}: {exc}"
                        )
                        continue
                    if len(text_hedge) == 1:
                        problems.append(
                            f"{where}: `{key}.{ident}` has a bare single-character hedge "
                            f"{hedge!r}; write the condition or a regex with a guard instead"
                        )
                        continue
                    compiled_hedges.append(text_hedge)
                if not compiled_hedges:
                    continue
                hedges = tuple(compiled_hedges)
            groups.append(Group(ident, tuple(compiled), str(entry.get("why", "")).strip(), hedges))
    return tuple(groups)


def load_cases(directory: Path = CASES_DIR, root: Path = REPO) -> tuple[list[Case], list[str]]:
    """Read every case, reporting structural problems instead of raising on the first one.

    `root` locates the package a case cites, so a test can point it at a copy whose rule was
    rewritten and assert that the case refuses to load.
    """
    problems: list[str] = []
    cases: list[Case] = []
    seen: set[str] = set()
    for path in sorted(directory.glob("*.yaml")):
        where = f"evals/cases/{path.name}"
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
            problems.append(f"{where}: cannot read the case ({exc})")
            continue
        if not isinstance(raw, dict):
            problems.append(f"{where}: a case must be a mapping")
            continue
        missing = [key for key in CASE_KEYS if key not in raw]
        if missing:
            problems.append(f"{where}: missing keys {missing}")
            continue
        ident = str(raw["id"]).strip()
        if ident != path.stem:
            problems.append(f"{where}: id {ident!r} does not match the file name")
        if ident in seen:
            problems.append(f"{where}: duplicate case id {ident!r}")
            continue
        seen.add(ident)
        rules = raw["rules"]
        if not isinstance(rules, list) or not rules:
            problems.append(f"{where}: `rules` must be a non-empty list")
            continue
        must = _groups(raw["must"], "must", where, problems)
        must_not = _groups(raw["must_not"], "must_not", where, problems)
        expect_fail = raw.get("expect_fail") or []
        if not isinstance(expect_fail, list):
            problems.append(f"{where}: `expect_fail` must be a list of must_not group ids")
            continue
        expect_fail = tuple(str(ident) for ident in expect_fail)
        unknown = [ident for ident in expect_fail if ident not in {group.id for group in must_not}]
        if unknown:
            problems.append(
                f"{where}: `expect_fail` names groups that are not in `must_not`: {unknown}"
            )
            continue
        missing_fail = [group.id for group in must_not if group.id not in expect_fail]
        if missing_fail:
            problems.append(
                f"{where}: `expect_fail` leaves `must_not` groups unexercised: {missing_fail}; "
                "the fail control has to trip every group, or that group is never checked"
            )
            continue
        anchors: list[str] = []
        raw_anchors = raw["anchors"]
        if not isinstance(raw_anchors, list) or not raw_anchors:
            problems.append(f"{where}: `anchors` must be a non-empty list of exact quotes")
            continue
        for anchor in raw_anchors:
            text_anchor = str(anchor).strip()
            if not text_anchor:
                problems.append(f"{where}: `anchors` entry is empty")
                continue
            anchors.append(text_anchor)
        if not any(anchor.startswith("#") for anchor in anchors):
            # `evals/README.md` asks for a heading plus the decision sentence: the heading is
            # what locates the rule when the sentences around it are edited.
            problems.append(
                f"{where}: `anchors` names no section heading; cite the heading the rule lives "
                "under as well as the sentence it scores"
            )
        if not any(not anchor.startswith("#") for anchor in anchors):
            problems.append(
                f"{where}: `anchors` names no decision excerpt; a heading alone survives "
                "the rule beneath it being rewritten, so cite the sentence it scores"
            )
        case = Case(
            id=ident,
            title=str(raw["title"]).strip(),
            skill=str(raw["skill"]).strip(),
            origin=str(raw["origin"]).strip(),
            rules=tuple(str(rule) for rule in rules),
            anchors=tuple(anchors),
            prompt=str(raw["prompt"]).strip(),
            fixture=str(raw["fixture"]).strip(),
            must=must,
            must_not=must_not,
            expect_fail=expect_fail,
        )
        text = package_text(case.skill, root)
        if not text:
            problems.append(f"{where}: skill {case.skill!r} has no SKILL.md")
            continue
        for rule in case.rules:
            if rule not in text:
                problems.append(
                    f"{where}: cited rule {rule!r} no longer occurs in {case.skill}; "
                    "the case scores text that is not there"
                )
        # A rule id is not enough: `R02` occurs in dozens of sentences, so a rewritten or
        # deleted rule keeps the case loadable while it asserts the old decision. The anchor
        # is the sentence the case scores, so changing its meaning has to break the load.
        for anchor in case.anchors:
            if not _anchor_alive(text, anchor):
                if anchor not in text:
                    detail = "no longer occurs"
                else:
                    detail = "only occurs next to a retirement marker"
                problems.append(
                    f"{where}: anchor {anchor!r} {detail} in {case.skill}; "
                    "the rule it cites was rewritten or removed, so the case asserts "
                    "text that is no longer there"
                )
        cases.append(case)
    return cases, problems


def check_controls(
    cases: list[Case],
    directory: Path = CONTROLS_DIR,
    scored: list[Result] | None = None,
) -> list[str]:
    """Demand a control that passes and one that fails: a rubric with no teeth fails here.

    `scored` collects the pass-control results so the caller can report them without
    reading and scoring the same file a second time: a failing pass control was reported
    both as a FAIL line and as an ERROR, with the same failures in both.
    """
    problems: list[str] = []
    for case in cases:
        for kind, expect_pass in (("pass", True), ("fail", False)):
            path = directory / f"{case.id}.{kind}.md"
            if not path.is_file():
                problems.append(f"{case.id}: missing control {path.name}")
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                problems.append(f"{case.id}: cannot read {path.name} ({exc})")
                continue
            result = score(case, text)
            if kind == "pass" and scored is not None:
                scored.append(result)
            if expect_pass:
                if not result.ok:
                    # The failures themselves are reported by the caller, which holds the
                    # scored result; repeating them here printed the same thing twice.
                    problems.append(f"{case.id}: the pass control does not satisfy its own case")
            elif result.ok:
                problems.append(
                    f"{case.id}: the fail control satisfies the case, so the rubric scores nothing"
                )
            elif not any(failure.startswith("forbidden ") for failure in result.failures):
                problems.append(
                    f"{case.id}: the fail control trips no must_not group, so the negative side "
                    "is never exercised"
                )
            else:
                for ident in case.expect_fail:
                    if not any(
                        failure.startswith(f"forbidden {ident}:") for failure in result.failures
                    ):
                        problems.append(
                            f"{case.id}: the fail control does not trip the declared must_not "
                            f"group {ident!r}, so the negative side is checked against any "
                            "group instead of the one this case was written for"
                        )
    return problems


def _transcripts(pairs: list[str], problems: list[str]) -> dict[str, str]:
    """`ID=PATH` arguments, read once so a typo is reported instead of silently skipped."""
    answers: dict[str, str] = {}
    for pair in pairs:
        ident, _, raw_path = pair.partition("=")
        ident = ident.strip()
        path = Path(raw_path).expanduser()
        if not ident or not raw_path or not path.is_file():
            problems.append(f"--transcript {pair!r}: expected ID=PATH of an existing file")
            continue
        if ident in answers:
            problems.append(
                f"--transcript {ident!r}: given more than once; only the first answer is "
                "scored, the later path would have silently replaced it"
            )
            continue
        try:
            answers[ident] = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            problems.append(f"--transcript {pair!r}: cannot read the file ({exc})")
    return answers


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score recorded decisions against evals/.")
    parser.add_argument(
        "--case",
        action="append",
        metavar="ID",
        help="limit to these case ids; an answer for any other case is reported, not scored",
    )
    parser.add_argument(
        "--transcript",
        action="append",
        default=[],
        metavar="ID=PATH",
        help="score an answer outside the control fixtures instead of checking the set",
    )
    parser.add_argument("--json", action="store_true", help="print a machine-readable report")
    args = parser.parse_args(argv)

    all_cases, problems = load_cases()
    known = {case.id for case in all_cases}
    cases = all_cases
    if args.case:
        wanted = set(args.case)
        problems.extend(f"--case {ident!r}: no such case" for ident in sorted(wanted - known))
        cases = [case for case in all_cases if case.id in wanted]

    results: list[Result] = []
    if args.transcript:
        answers = _transcripts(args.transcript, problems)
        selected = {case.id for case in cases}
        for ident in sorted(set(answers) - known):
            problems.append(f"--transcript {ident!r}: no such case")
        for ident in sorted((set(answers) & known) - selected):
            problems.append(
                f"--transcript {ident!r}: left unscored because --case does not select it; "
                "select that case or drop the answer"
            )
        if args.case:
            # The two selectors have to name the same range, in both directions: an answer
            # outside the range is reported above, and a selected case without an answer
            # was silently left unscored, so the run read like a clean pass over it.
            for ident in sorted(selected - set(answers)):
                problems.append(
                    f"--case {ident!r}: no --transcript answer for it; the selected range and "
                    "the answers have to be the same, so drop the --case filter or add the "
                    "missing answer"
                )
        for case in cases:
            if case.id in answers:
                results.append(score(case, answers[case.id]))
    else:
        # The pass control is scored once, here; reading and scoring it again reported a
        # failing pass control twice, as a FAIL line and as an ERROR with the same failures.
        problems.extend(check_controls(cases, CONTROLS_DIR, scored=results))

    if not results:
        # `0/0 cases scored ok` reads like a clean run. Nothing was scored, so it is not one.
        problems.append("no case was scored: the arguments selected nothing to score")

    failed = [result for result in results if not result.ok]
    if args.json:
        print(
            json.dumps(
                {
                    "cases": [
                        {"id": result.case_id, "ok": result.ok, "failures": result.failures}
                        for result in results
                    ],
                    "problems": problems,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        for result in results:
            mark = "PASS" if result.ok else "FAIL"
            print(f"{mark} {result.case_id}")
            for failure in result.failures:
                print(f"     {failure}")
        for problem in problems:
            print(f"ERROR {problem}")
        print(
            f"\n{len(results) - len(failed)}/{len(results)} cases scored ok, {len(problems)} problems"
        )

    return 1 if problems or failed else 0


if __name__ == "__main__":
    sys.exit(main())
