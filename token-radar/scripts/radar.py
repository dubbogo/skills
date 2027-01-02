#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""free-token-radar — 聚合 GitHub 上多个免费 LLM API / 额度情报源为本地可查询目录。

用法:
    python scripts/radar.py sync            # 拉取所有源，更新目录 + 快照，生成当日报告
    python scripts/radar.py report          # 重新打印最新报告
    python scripts/radar.py query <关键词>  # 在本地目录中检索
    python scripts/radar.py stats           # 数据概览

运行数据默认存放在 ~/.token-radar（可用环境变量 TOKEN_RADAR_HOME 覆盖），
不写入技能包目录。
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DATA_HOME = Path(os.environ.get("TOKEN_RADAR_HOME") or (Path.home() / ".token-radar"))
DATA_DIR = DATA_HOME / "data"
SNAP_DIR = DATA_DIR / "snapshots"
REPORT_DIR = DATA_HOME / "reports"
CATALOG = DATA_DIR / "catalog.json"
RAW_DIR = DATA_DIR / "raw"

TODAY = datetime.date.today().isoformat()

RAW = "https://raw.githubusercontent.com"
SOURCES: dict[str, dict] = {
    "free-llm-intel": {
        "label": "rockbenben/free-llm-intel",
        "url": f"{RAW}/rockbenben/free-llm-intel/main/docs/feeds/intel-changes.json",
    },
    "token-fbi": {
        "label": "hope0719/token-fbi",
        "url": f"{RAW}/hope0719/token-fbi/main/data.json",
    },
    "freetoken": {
        "label": "AIPMAndy/FreeToken",
        "url": f"{RAW}/AIPMAndy/FreeToken/main/data/providers.json",
    },
    "ai-freebie-radar": {
        "label": "haiying-ai/ai-freebie-radar",
        "url": f"{RAW}/haiying-ai/ai-freebie-radar/main/data/activities.json",
    },
    "ai-welfare-hub-apis": {
        "label": "wynx1123/ai-welfare-hub (apis)",
        "url": f"{RAW}/wynx1123/ai-welfare-hub/main/data/free-apis.json",
    },
    "ai-welfare-hub-sites": {
        "label": "wynx1123/ai-welfare-hub (sites)",
        "url": f"{RAW}/wynx1123/ai-welfare-hub/main/data/sites.json",
    },
    "ai-coding-welfare": {
        "label": "panxunying/ai-coding-welfare",
        "url": f"{RAW}/panxunying/ai-coding-welfare/main/data/sites.json",
    },
    "free-newapi": {
        "label": "kirito8/free-newapi",
        "url": f"{RAW}/kirito8/free-newapi/main/README.md",
        "format": "text",
    },
}

# 合并同名条目时主字段的可信度优先级（越靠前越优先）
PRIORITY = [
    "token-fbi",
    "freetoken",
    "free-llm-intel",
    "ai-freebie-radar",
    "ai-welfare-hub-apis",
    "ai-welfare-hub-sites",
    "ai-coding-welfare",
    "free-newapi",
]

KIND_LABEL = {
    "official": "官方API/平台",
    "relay": "商业中转站",
    "community": "公益站",
    "activity": "活动/积分",
    "tool": "客户端/工具",
}


# ---------------------------------------------------------------- fetch ----


def fetch_source(url: str, as_text: bool = False, retries: int = 2, timeout: int = 40):
    last = None
    for i in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "free-token-radar/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read().decode("utf-8")
                return body if as_text else json.loads(body)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"fetch failed: {url}: {last}")


# ---------------------------------------------------------- normalizers ----


def norm_key(name: str) -> str:
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", (name or "").lower())


def as_date(s):
    """严格解析 YYYY-MM-DD（或以其开头的 ISO 时间）；格式对但日期不存在时返回 None。"""
    if not isinstance(s, str):
        return None
    head = s.strip()[:10]
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", head):
        return None
    try:
        return datetime.date.fromisoformat(head).isoformat()
    except ValueError:
        return None


def fmt_credits(cr: dict) -> str:
    if not cr:
        return ""
    unit = cr.get("unit") or ""
    unit_map = {"usd": "$", "site-usd": "站内刀", "point": "积分", "cny": "¥", "tokens": "tokens"}
    u = unit_map.get(unit, unit)
    parts = []
    if cr.get("signup") is not None:
        parts.append(f"注册送 {cr['signup']}{u}")
    if cr.get("invite") is not None:
        parts.append(f"邀请送 {cr['invite']}{u}")
    if cr.get("dailyCheckin") is not None:
        parts.append(f"每日签到 {cr['dailyCheckin']}{u}")
    note = cr.get("dailyNote")
    if note:
        parts.append(str(note)[:60])
    return " · ".join(parts)


def clean(s, limit=400):
    if not s:
        return ""
    s = re.sub(r"\s+", " ", str(s)).strip()
    return s[:limit]


def require_list(data, key: str, source: str) -> list:
    """源 schema 变化时宁可报错，也不要把缺字段当空列表悄悄删掉旧条目。"""
    if not isinstance(data, dict) or key not in data:
        raise ValueError(f"{source}: 响应缺少字段 {key!r}")
    val = data[key]
    if not isinstance(val, list):
        raise ValueError(f"{source}: 字段 {key!r} 应为数组，实际为 {type(val).__name__}")
    return val


def entry(
    name,
    kind,
    summary="",
    free_tier="",
    url="",
    signup_url="",
    expires=None,
    status="active",
    verified=None,
    tags=None,
    source="",
    uid=None,
):
    exp = as_date(expires)
    # 上游明确给了到期日但不是可解析的日期字符串（含 0 / False / 时间戳）都算数据异常，
    # 不能因为 clean() 把假值折叠成空串就当作「无期限」。
    raw_exp = (
        ""
        if expires is None or (isinstance(expires, str) and not expires.strip())
        else clean(repr(expires) if not isinstance(expires, str) else expires, 40)
    )
    status = status or "active"
    # 导航站的注册链接常带 aff / ref / utm 等归因参数；在统一入口处去掉，
    # 不让目录替清单维护者做推广。非 http(s) 链接一律丢弃。
    url, _ = strip_referral(url)
    signup_url, signup_stripped = strip_referral(signup_url)
    tags = [t for t in (tags or []) if t]
    if signup_stripped:
        tags.append("referral-stripped")
    if status == "active" and raw_exp and not exp:
        # 上游给了到期日但日期非法：不能当作无期限有效，留原值便于追查。
        status = "invalid_expiry"
    elif status == "active" and exp and exp < TODAY:
        status = "expired"
    out = {
        "uid": uid or norm_key(name),
        "name": name.strip(),
        "kind": kind,
        "summary": clean(summary),
        "free_tier": clean(free_tier),
        "url": url or "",
        "signup_url": signup_url or "",
        "expires": exp,
        "status": status,
        "verified": as_date(verified),
        "tags": tags,
        "sources": [source] if source else [],
    }
    if status == "invalid_expiry":
        out["expires_raw"] = raw_exp
    return out


def norm_token_fbi(data: dict) -> tuple[list[dict], list[dict]]:
    out = []
    for it in require_list(data, "items", "token-fbi"):
        cat = it.get("category") or ""
        kind = {"model": "official", "event": "activity", "tool": "tool"}.get(cat, "official")
        ft = it.get("free_type") or ""
        quota = clean(it.get("quota"), 300)
        # validity 是混合字段：多数为空，少数是到期日，其余是「每周免费额度」这类描述，
        # 只有以日期开头的才当 expires，描述文本并入 summary，不能当成非法日期判死。
        validity_raw = it.get("validity")
        validity = as_date(validity_raw)
        validity_note = "" if validity or not isinstance(validity_raw, str) else clean(validity_raw, 80)
        status = "active"
        if validity and validity < TODAY:
            status = "expired"
        note = it.get("note") or quota
        if validity_note and validity_note not in note:
            note = f"{note}；有效期：{validity_note}" if note else f"有效期：{validity_note}"
        out.append(
            entry(
                name=it.get("name") or "",
                kind=kind,
                summary=note,
                free_tier=(f"{ft} · {quota}" if ft else quota),
                url=it.get("intel_url") or it.get("entry_url") or "",
                signup_url=it.get("entry_url") or "",
                expires=validity,
                status=status,
                verified=it.get("last_verified"),
                tags=[cat, ft, it.get("modality")] + (it.get("gates") or []),
                source="token-fbi",
            )
        )
    return out, []


def norm_freetoken(data: dict) -> tuple[list[dict], list[dict]]:
    """AIPMAndy/FreeToken 的 providers.json。

    只收确认存在免费额度的类型（free / trial / mixed）；kind=paid 是已取消免费
    或纯付费条目，kind=check 是「传闻不成立 / 待核验」的澄清条目，都不进免费目录。
    """
    out = []
    labels = {"free": "长期免费", "mixed": "长期免费（部分模型）", "trial": "限时/试用免费"}
    for it in require_list(data, "providers", "freetoken"):
        fkind = (it.get("kind") or "").strip().lower()
        label = labels.get(fkind)
        if not label:
            continue
        quota = clean(it.get("quota"), 300)
        summary = "；".join(x for x in (it.get("summary"), it.get("limits")) if x)
        out.append(
            entry(
                name=it.get("name") or "",
                kind="official",
                summary=summary,
                free_tier=f"{label} · {quota}" if quota else label,
                url=it.get("source") or it.get("portal") or "",
                signup_url=it.get("portal") or "",
                expires=it.get("expires"),
                verified=it.get("checked"),
                tags=["freetoken", fkind, it.get("region"), it.get("scope")],
                source="freetoken",
            )
        )
    return out, []


def norm_freebie_radar(data: dict) -> tuple[list[dict], list[dict]]:
    out = []
    for it in require_list(data, "data", "ai-freebie-radar"):
        name = f"{it.get('platform', '')} · {it.get('title', '')}".strip(" ·")
        out.append(
            entry(
                name=name,
                kind="activity",
                summary=it.get("summary") or it.get("rules") or "",
                free_tier=it.get("credit_value") or "",
                url=it.get("url") or "",
                expires=it.get("expires_at"),
                status=it.get("status") or "active",
                verified=it.get("checked_at") or it.get("last_updated"),
                tags=[it.get("category"), it.get("platform_type"), it.get("source")],
                source="ai-freebie-radar",
                uid=("radar:" + str(it["id"])) if it.get("id") is not None else None,
            )
        )
    return out, []


def norm_hub_apis(data: dict) -> tuple[list[dict], list[dict]]:
    out = []
    for it in require_list(data, "providers", "ai-welfare-hub-apis"):
        summary = it.get("highlight") or ""
        extra = []
        if it.get("baseUrl"):
            extra.append(f"BaseURL: {it['baseUrl']}")
        if it.get("models"):
            extra.append(f"{it['models']} 个模型")
        if it.get("signup"):
            extra.append(f"注册: {it['signup']}")
        if it.get("context"):
            extra.append(f"上下文 {it['context']}")
        out.append(
            entry(
                name=it.get("name") or "",
                kind="official",
                summary="；".join([summary] + extra),
                free_tier=it.get("freeTier") or "",
                url=it.get("url") or "",
                tags=["official-free-tier"],
                source="ai-welfare-hub-apis",
            )
        )
    return out, []


def norm_sites(data: dict, source: str) -> tuple[list[dict], list[dict]]:
    out = []
    for it in require_list(data, "sites", source):
        board = it.get("board") or ("public" if "board" not in it else "")
        kind = "relay" if board == "relay" else "community"
        cr = fmt_credits(it.get("credits") or {})
        summary = it.get("subtitle") or ""
        remarks = it.get("remarks") or it.get("caveats") or ""
        if remarks:
            summary = f"{summary} | {remarks}"
        out.append(
            entry(
                name=it.get("name") or "",
                kind=kind,
                summary=summary,
                free_tier=cr,
                url=it.get("homeUrl") or "",
                signup_url=it.get("signupUrl") or "",
                tags=[board] + (it.get("tags") or []),
                source=source,
            )
        )
    return out, []


def norm_intel_changes(data: dict) -> tuple[list[dict], list[dict]]:
    """返回 (entries=[], changes). 变化流作为 changes 单独处理。"""
    changes = []
    for row in require_list(data, "items", "free-llm-intel"):
        if not isinstance(row, (list, tuple)) or len(row) < 5:
            continue
        date, ctype, vendor, name, summary = row[0], row[1], row[2], row[3], row[4]
        detail = clean(row[5] if len(row) > 5 else "", 240)
        url = row[6] if len(row) > 6 else ""
        changes.append(
            {
                "date": as_date(date) or "",
                "type": ctype,
                "vendor": vendor,
                "name": name,
                "summary": clean(summary, 500),
                "detail": detail,
                "url": url if isinstance(url, str) and url.startswith("http") else "",
            }
        )
    changes.sort(key=lambda x: x["date"], reverse=True)
    return [], changes


REFERRAL_PARAMS = re.compile(r"^(aff_?.*|utm_.*|ref|referral.*|invite.*|promo.*|source|share.*|code|via)$", re.I)


def strip_referral(url: str) -> tuple[str, bool]:
    """去掉上游清单里夹带的推广 / 归因参数，返回 (干净链接, 是否去掉了参数)。

    导航站的注册链接常带 ``?aff=xxx``，直接当 signup_url 展示等于替清单维护者
    做推广；路径保留，只清查询串与 fragment 里的归因参数。
    """
    if not isinstance(url, str) or not url.startswith(("http://", "https://")):
        return "", False
    parts = urllib.parse.urlsplit(url)
    query_pairs = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
    kept = [(k, v) for k, v in query_pairs if not REFERRAL_PARAMS.match(k)]
    stripped = len(kept) != len(query_pairs)
    # new-api 风格的 `/#/register?aff=...`：fragment 里也可能有归因参数。
    fpath, _, fquery = parts.fragment.partition("?")
    frag_pairs = urllib.parse.parse_qsl(fquery, keep_blank_values=True)
    fkept = [(k, v) for k, v in frag_pairs if not REFERRAL_PARAMS.match(k)]
    stripped = stripped or len(fkept) != len(frag_pairs)
    fragment = fpath
    if fkept:
        fragment += "?" + urllib.parse.urlencode(fkept)
    if fragment and not fragment.startswith("#") and parts.fragment.startswith("#"):
        fragment = "#" + fragment
    query = urllib.parse.urlencode(kept)
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, query, fragment)), stripped


class _Row:
    __slots__ = ("cells", "links")

    def __init__(self):
        self.cells: list[str] = []
        self.links: dict[int, str] = {}


class _TableParser(HTMLParser):
    """抽取 README 里所有 ``<table>`` 的行；单元格按 ``</td>`` 或下一个 ``<td>`` / ``</tr>``
    结束，不依赖上游把 ``<td>`` / ``<strong>`` 等标签闭合正确；嵌套表按深度归属。

    行结构：``row.cells[i]`` 是第 i 格的文本，``row.links[i]`` 是该格里的第一个 ``href``。
    导航站把地址放在 ``<a href>`` 而非文本里。
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables: list[list[_Row]] = []
        self._depth = 0
        self._row: _Row | None = None
        self._cell: list[str] | None = None

    def _close_cell(self):
        if self._cell is not None and self._row is not None:
            self._row.cells.append(" ".join("".join(self._cell).split()))
        self._cell = None

    def _close_row(self):
        self._close_cell()
        if self._row is not None:
            if any(c for c in self._row.cells):
                self.tables[-1].append(self._row)
            self._row = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._close_row()
            self._depth += 1
            self.tables.append([])
        elif tag == "tr" and self._depth:
            self._close_row()
            self._row = _Row()
        elif tag in ("td", "th") and self._row is not None:
            self._close_cell()
            self._cell = []
        elif tag == "a" and self._cell is not None:
            href = dict(attrs).get("href") or ""
            if href and not self._row.links.get(len(self._row.cells)):
                self._row.links[len(self._row.cells)] = href

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._close_cell()
        elif tag == "tr":
            self._close_row()
        elif tag == "table":
            self._close_row()
            self._depth = max(0, self._depth - 1)

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def _md_cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


MD_SEPARATOR = re.compile(r"^\|\s*:?-{2,}[\s:|-]*\|?\s*$")


def _http_url(cell: str) -> str:
    m = re.search(r"https?://[^\s)`<>\"]+", cell or "")
    return m.group(0) if m else ""


def norm_free_newapi(text: str) -> tuple[list[dict], list[dict]]:
    """kirito8/free-newapi 的 README（无 JSON）。

    - 公益中转站：HTML 表格（名称 / 地址 / 免费额度 / 覆盖模型 / 备注），kind=community。
    - 官方免费额度平台：Markdown 表格（平台 / 地址 / 免费额度 / 亮点），kind=official。
    - 只收标题为「公益中转站」与「官方免费额度平台」两节；开源工具表不进免费目录。
    - 注册链接里的 aff / utm 等归因参数会被去掉，并打 ``referral-stripped`` 标签。
    """
    if not isinstance(text, str) or "free" not in text.lower():
        raise ValueError("free-newapi: README 内容为空或不是预期的清单页")
    sections = re.split(r"^## +", text, flags=re.M)
    wanted = {"一、公益中转站", "二、官方免费额度平台"}
    out: list[dict] = []
    for sec in sections:
        title = sec.split("\n", 1)[0].strip()
        if title not in wanted:
            continue
        body = sec.split("\n", 1)[1] if "\n" in sec else ""
        if title.startswith("一"):
            parser = _TableParser()
            parser.feed(body)
            rows = [r for table in parser.tables for r in table if not r.cells[0].startswith("名称")]
            for cells in rows:
                if len(cells.cells) < 3 or not cells.cells[0]:
                    continue
                name, quota, models = cells.cells[0], cells.cells[2], (cells.cells[3] if len(cells.cells) > 3 else "")
                note = cells.cells[4] if len(cells.cells) > 4 else ""
                # 原样交给 entry()，由它统一去归因参数并打 referral-stripped 标签。
                url = _http_url(cells.links.get(1, "")) or _http_url(cells.cells[1])
                summary = "；".join(x for x in (models, note) if x)
                tags = ["free-newapi"]
                if "付费中转站" in note:
                    tags.append("paid-relay")
                if "Linux Do" in note:
                    tags.append("linuxdo-gate")
                out.append(
                    entry(
                        name=name,
                        kind="community",
                        summary=summary,
                        free_tier=quota,
                        url=url,
                        signup_url=url,
                        verified=_readme_verified(text),
                        tags=tags,
                        source="free-newapi",
                    )
                )
        else:
            for line in body.splitlines():
                # 分隔线只认整行都是 | : - 的行，不能用子串判断，否则「3---5 美元」这类数据行会被误删。
                if not line.startswith("|") or MD_SEPARATOR.match(line) or line.startswith("| 平台"):
                    continue
                cells = _md_cells(line)
                if len(cells) < 4 or not cells[0]:
                    continue
                name, addr, quota, highlight = cells[0], cells[1], cells[2], cells[3]
                url = _http_url(addr)
                out.append(
                        entry(
                            name=name,
                            kind="official",
                            summary=highlight,
                            free_tier=quota,
                            url=url,
                            signup_url=url,
                            verified=_readme_verified(text),
                            tags=["free-newapi", "official-free-tier"],
                            source="free-newapi",
                        )
                    )
    if not out:
        raise ValueError("free-newapi: README 里没有解析到任何清单条目（结构可能已变化）")
    return out, []


def _readme_verified(text: str) -> str | None:
    m = re.search(r"核验时间[：:]\s*\**\s*(\d{4}-\d{2}-\d{2})", text)
    return m.group(1) if m else None


NORMALIZERS = {
    "free-llm-intel": norm_intel_changes,
    "token-fbi": norm_token_fbi,
    "freetoken": norm_freetoken,
    "ai-freebie-radar": norm_freebie_radar,
    "ai-welfare-hub-apis": norm_hub_apis,
    "ai-welfare-hub-sites": lambda d: norm_sites(d, "ai-welfare-hub-sites"),
    "ai-coding-welfare": lambda d: norm_sites(d, "ai-coding-welfare"),
    "free-newapi": norm_free_newapi,
}


# --------------------------------------------------------------- merge ----


def merge_entries(raw_entries: list[dict]) -> list[dict]:
    by_uid: dict[str, dict] = {}
    for e in raw_entries:
        uid = e["uid"]
        cur = by_uid.get(uid)
        if cur is None:
            by_uid[uid] = e
            continue
        # cur 的 sources 优先级高则保留其主字段，只合并缺失字段
        cur_rank = min(PRIORITY.index(s) for s in cur["sources"] if s in PRIORITY)
        new_rank = min(PRIORITY.index(s) for s in e["sources"] if s in PRIORITY)
        primary, secondary = (cur, e) if cur_rank <= new_rank else (e, cur)
        for k in ("summary", "free_tier", "url", "signup_url", "expires", "verified"):
            if not primary.get(k) and secondary.get(k):
                primary[k] = secondary[k]
        # 状态以高优先级源为准，低优先级源的默认 active 不能把已过期条目复活。
        if not primary.get("status"):
            primary["status"] = secondary.get("status") or "active"
        for s in e["sources"]:
            if s not in primary["sources"]:
                primary["sources"].append(s)
        for t in e["tags"]:
            if t and t not in primary["tags"]:
                primary["tags"].append(t)
        by_uid[uid] = primary
    merged = list(by_uid.values())
    for e in merged:
        if e.get("status") == "active" and e.get("expires") and e["expires"] < TODAY:
            e["status"] = "expired"
    return sorted(merged, key=lambda x: (x["kind"], x["name"].lower()))


# ---------------------------------------------------------------- sync ----


def load_prev_snapshot() -> dict | None:
    if not SNAP_DIR.exists():
        return None
    files = sorted(p for p in SNAP_DIR.glob("*.json") if p.stem < TODAY)
    if not files:
        return None
    try:
        return json.loads(files[-1].read_text(encoding="utf-8"))
    except Exception:
        return None


def load_catalog() -> dict | None:
    if not CATALOG.exists():
        return None
    try:
        return json.loads(CATALOG.read_text(encoding="utf-8"))
    except Exception:
        return None


def do_sync() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SNAP_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    prev_cat = load_catalog()
    all_entries: list[dict] = []
    all_changes: list[dict] = []
    status: list[dict] = []
    ok_count = 0

    for sid, cfg in SOURCES.items():
        try:
            as_text = cfg.get("format") == "text"
            data = fetch_source(cfg["url"], as_text=as_text)
            (RAW_DIR / f"{sid}.{'md' if as_text else 'json'}").write_text(
                data if as_text else json.dumps(data, ensure_ascii=False), encoding="utf-8"
            )
            entries, changes = NORMALIZERS[sid](data)
            for c in changes:
                c.setdefault("source", sid)
            all_entries.extend(entries)
            all_changes.extend(changes)
            ok_count += 1
            status.append(
                {
                    "source": sid,
                    "label": cfg["label"],
                    "ok": True,
                    "count": len(entries) + len(changes),
                    "note": f"{len(entries)} 条目"
                    + (f" / {len(changes)} 条变化" if changes else ""),
                }
            )
            print(f"[ok]   {sid}: {len(entries)} entries, {len(changes)} changes")
        except Exception as e:  # noqa: BLE001
            # 失败的源沿用上次目录里属于它的条目与变化，避免一次同步就把它们删掉。
            cached_entries = [
                x for x in (prev_cat or {}).get("entries", []) if sid in x.get("sources", [])
            ]
            cached_changes = [
                c for c in (prev_cat or {}).get("changes", []) if c.get("source") == sid
            ]
            all_entries.extend(cached_entries)
            all_changes.extend(cached_changes)
            cached_note = (
                f"沿用上次缓存 {len(cached_entries)} 条"
                if cached_entries
                else ("沿用上次缓存的变化流" if cached_changes else "无缓存可用")
            )
            status.append(
                {
                    "source": sid,
                    "label": cfg["label"],
                    "ok": False,
                    "count": len(cached_entries) + len(cached_changes),
                    "note": f"{str(e)[:80]}；{cached_note}",
                }
            )
            print(f"[fail] {sid}: {e}")

    if ok_count == 0:
        # 全部失败：保留旧目录与旧快照，只把本次失败状态记下来，让 stats / report 能看到。
        if prev_cat is not None:
            prev_cat["sources"] = status
            prev_cat["last_attempt_at"] = datetime.datetime.now().isoformat(timespec="seconds")
            prev_cat["last_attempt_ok"] = False
            CATALOG.write_text(json.dumps(prev_cat, ensure_ascii=False, indent=1), encoding="utf-8")
            report = build_report(prev_cat, load_prev_snapshot())
            (REPORT_DIR / f"{TODAY}.md").write_text(report, encoding="utf-8")
            print(
                f"所有数据源均失败：保留上次目录 {CATALOG}，并在报告中标出失败源。",
                file=sys.stderr,
            )
        else:
            print("所有数据源均失败，且无旧目录可保留。", file=sys.stderr)
        return 1

    # changes 去重（同 summary 保留一条）
    seen = set()
    uniq_changes = []
    for c in sorted(all_changes, key=lambda x: x["date"], reverse=True):
        k = (c["date"], c["vendor"], c["summary"][:80])
        if k in seen:
            continue
        seen.add(k)
        uniq_changes.append(c)

    entries = merge_entries(all_entries)

    attempt_at = datetime.datetime.now().isoformat(timespec="seconds")
    catalog = {
        "updated_at": attempt_at,
        "last_attempt_at": attempt_at,
        "last_attempt_ok": ok_count == len(SOURCES),
        "count": len(entries),
        "entries": entries,
        "changes": uniq_changes[:120],
        "sources": status,
    }
    CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=1), encoding="utf-8")

    snap_path = SNAP_DIR / f"{TODAY}.json"
    snap = {
        "date": TODAY,
        "generated_at": catalog["updated_at"],
        "entries": entries,
        "changes": uniq_changes[:300],
        "sources": status,
    }
    snap_path.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")

    report = build_report(catalog, load_prev_snapshot())
    report_path = REPORT_DIR / f"{TODAY}.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"\n目录已更新: {CATALOG} ({len(entries)} 条)")
    print(f"报告已生成: {report_path}")
    return 0


# -------------------------------------------------------------- report ----


def table_row(cells: list[str]) -> str:
    return "| " + " | ".join(c.replace("|", "\\|").replace("\n", " ") for c in cells) + " |"


def link_of(e: dict) -> str:
    u = e.get("signup_url") or e.get("url") or ""
    if not u:
        return "—"
    label = "注册/入口" if e.get("signup_url") and e.get("signup_url") != e.get("url") else "链接"
    return f"[{label}]({u})"


def is_live(e: dict, today: datetime.date) -> bool:
    """条目当前是否仍可用：状态为 active 且过期日不早于今天。"""
    if e.get("status") != "active":
        return False
    exp = e.get("expires")
    if not exp:
        return True
    try:
        return datetime.date.fromisoformat(exp) >= today
    except ValueError:
        # 到期日无法解析时不能当作永久有效。
        return False


def build_report(catalog: dict, prev: dict | None) -> str:
    entries = catalog["entries"]
    changes = catalog["changes"]
    today = datetime.date.fromisoformat(TODAY)
    lines: list[str] = []
    a = lines.append

    a(f"# 免费 Token 情报 · {TODAY}")
    a("")
    ok_sources = sum(1 for s in catalog["sources"] if s["ok"])
    total_sources = len(catalog["sources"])
    degraded = (
        f"（{total_sources - ok_sources} 个源失败，失败源沿用上次缓存）"
        if ok_sources < total_sources
        else ""
    )
    a(
        f"> 数据更新: {catalog['updated_at']} · 目录 {len(entries)} 条 · 数据源 {ok_sources}/{total_sources} 正常{degraded}"
    )
    a("")

    # 1. 官方变化流
    if prev:
        since = prev.get("date", "")
        fresh_changes = [c for c in changes if c["date"] > since or (c["date"] == since and True)]
        # 偏好只显示相对上次快照新增的日期段
        fresh_changes = [c for c in changes if c["date"] >= since]
        if prev.get("changes"):
            prev_sig = {(c["date"], c["vendor"], c["summary"][:80]) for c in prev["changes"]}
            fresh_changes = [
                c for c in changes if (c["date"], c["vendor"], c["summary"][:80]) not in prev_sig
            ]
    else:
        since = (today - datetime.timedelta(days=1)).isoformat()
        fresh_changes = [c for c in changes if c["date"] >= since]

    a("## 🔥 官方额度/政策变化")
    a("")
    if fresh_changes:
        for c in fresh_changes[:15]:
            src = f" [来源]({c['url']})" if c.get("url") else ""
            s = c["summary"]
            if len(s) > 170:
                s = s[:170].rstrip() + "…"
            a(f"- **{c['date']} · {c['name']}**：{s}{src}")
    else:
        a("（相对上次同步无新的官方变化条目）")
    a("")

    # 2. diff
    added, removed, changed = [], [], []
    if prev:
        prev_map = {e["uid"]: e for e in prev.get("entries", [])}
        cur_map = {e["uid"]: e for e in entries}
        added = [e for uid, e in cur_map.items() if uid not in prev_map]
        removed = [e for uid, e in prev_map.items() if uid not in cur_map]
        for uid, e in cur_map.items():
            p = prev_map.get(uid)
            if not p:
                continue
            diffs = []
            for k in ("free_tier", "expires", "status", "url"):
                if (p.get(k) or "") != (e.get(k) or ""):
                    diffs.append(f"{k}: {p.get(k) or '∅'} → {e.get(k) or '∅'}")
            if diffs:
                changed.append((e, diffs))

    a("## 🆕 今日新增条目")
    a("")
    if prev is None:
        a("（首次运行，已建立基线快照，从明天开始显示增量。）")
    elif added:
        for e in added[:40]:
            ft = f"｜{e['free_tier']}" if e.get("free_tier") else ""
            a(
                f"- **{e['name']}** `{KIND_LABEL.get(e['kind'], e['kind'])}`{ft} — {link_of(e)}（{', '.join(e['sources'])}）"
            )
        if len(added) > 40:
            a(f"- …… 另有 {len(added) - 40} 条")
    else:
        a("（无）")
    a("")

    a("## ♻️ 发生变化")
    a("")
    if changed:
        for e, diffs in changed[:30]:
            a(f"- **{e['name']}**：{'；'.join(diffs)}")
    else:
        a("（无）")
    a("")

    a("## 🗑️ 下线 / 失效")
    a("")
    if removed:
        for e in removed[:30]:
            a(f"- ~~{e['name']}~~（{', '.join(e['sources'])}）")
    else:
        a("（无）")
    a("")

    # 3. 临期
    a("## ⏳ 7 天内到期")
    a("")
    expiring = []
    for e in entries:
        if not is_live(e, today) or not e.get("expires"):
            continue
        try:
            d = datetime.date.fromisoformat(e["expires"])
        except ValueError:
            continue
        if today <= d <= today + datetime.timedelta(days=7):
            expiring.append((d, e))
    expiring.sort(key=lambda row: (row[0], row[1]["name"].lower()))
    if expiring:
        a("| 到期日 | 名称 | 类型 | 额度 | 链接 |")
        a("|---|---|---|---|---|")
        for d, e in expiring[:30]:
            a(
                table_row(
                    [
                        d.isoformat(),
                        e["name"],
                        KIND_LABEL.get(e["kind"], e["kind"]),
                        e.get("free_tier", "")[:60],
                        link_of(e),
                    ]
                )
            )
    else:
        a("（无）")
    a("")

    # 4. 常驻官方免费
    a("## 📌 官方常设免费（长期/免费层）")
    a("")
    official = [
        e
        for e in entries
        if e["kind"] == "official"
        and is_live(e, today)
        and any(
            k in (e.get("free_tier") or "") for k in ("长期免费", "免费层", "每日赠送", "每日签到")
        )
    ]
    official.sort(key=lambda x: x["name"].lower())
    if official:
        a("| 名称 | 免费额度 | 入口 |")
        a("|---|---|---|")
        for e in official[:30]:
            a(table_row([e["name"], (e.get("free_tier") or "")[:100], link_of(e)]))
        if len(official) > 30:
            a(f"（共 {len(official)} 条，此处显示 30 条）")
    else:
        a("（无）")
    a("")

    # 5. 福利站速览（按额度）
    a("## 🎁 中转站 / 公益站（带注册/签到额度）")
    a("")
    sites = [
        e
        for e in entries
        if e["kind"] in ("relay", "community") and e.get("free_tier") and is_live(e, today)
    ]
    sites.sort(key=lambda x: (x["kind"], x["name"].lower()))
    if sites:
        a("| 名称 | 类型 | 额度 | 入口 |")
        a("|---|---|---|---|")
        for e in sites[:30]:
            a(
                table_row(
                    [
                        e["name"],
                        KIND_LABEL.get(e["kind"], e["kind"]),
                        e["free_tier"][:80],
                        link_of(e),
                    ]
                )
            )
        if len(sites) > 30:
            a(f"（共 {len(sites)} 条，此处显示 30 条）")
    else:
        a("（无）")
    a("")

    # 6. 数据源状态
    a("## 📡 数据源状态")
    a("")
    a("| 源 | 状态 | 条目数 | 说明 |")
    a("|---|---|---|---|")
    for s in catalog["sources"]:
        a(table_row([s["label"], "✅" if s["ok"] else "❌", str(s["count"]), s["note"]]))
    a("")

    # 7. 小结提示
    a("## 💡 提示")
    a("")
    a(
        "- 中转/公益站属于第三方转发，隐私与稳定性无保障，只在非敏感、非生产场景使用；生产与敏感代码请走官方 API。"
    )
    a("- 标明「需绑卡」的官方免费额度注意设置预算告警，避免自动扣费。")
    a("- 数据全部来自开源情报仓库的公开 JSON，领取前请以官方页面为准。")
    a("")
    return "\n".join(lines)


# --------------------------------------------------------------- query ----


def do_query(kw: str, kind: str | None, limit: int, as_json: bool) -> int:
    if not CATALOG.exists():
        print("尚无本地目录，请先运行: python radar.py sync", file=sys.stderr)
        return 1
    cat = json.loads(CATALOG.read_text(encoding="utf-8"))
    k = kw.lower()
    hits = []
    for e in cat["entries"]:
        if kind and e["kind"] != kind:
            continue
        hay = " ".join(
            [e["name"], e.get("free_tier", ""), e.get("summary", ""), " ".join(e.get("tags", []))]
        ).lower()
        if k in hay:
            hits.append(e)
    hits.sort(key=lambda x: (x["kind"], x["name"].lower()))
    if as_json:
        print(json.dumps(hits[:limit], ensure_ascii=False, indent=1))
        return 0
    if not hits:
        print(f"未找到包含「{kw}」的条目。")
        return 0
    today = datetime.date.today()
    print(
        f"# 检索「{kw}」· {len(hits)} 条" + (f"（显示前 {limit} 条）" if len(hits) > limit else "")
    )
    print()
    print("| 名称 | 类型 | 状态 | 到期 | 免费额度 | 摘要 | 入口 |")
    print("|---|---|---|---|---|---|---|")
    for e in hits[:limit]:
        live = is_live(e, today)
        status_text = "有效" if live else (e.get("status") or "—")
        if live and e.get("expires"):
            status_text += (
                "（临期）"
                if e["expires"] <= (today + datetime.timedelta(days=7)).isoformat()
                else ""
            )
        print(
            table_row(
                [
                    e["name"],
                    KIND_LABEL.get(e["kind"], e["kind"]),
                    status_text,
                    e.get("expires") or "—",
                    (e.get("free_tier") or "—")[:80],
                    (e.get("summary") or "—")[:100],
                    link_of(e),
                ]
            )
        )
    return 0


def do_stats() -> int:
    if not CATALOG.exists():
        print("尚无本地目录，请先运行: python radar.py sync", file=sys.stderr)
        return 1
    cat = json.loads(CATALOG.read_text(encoding="utf-8"))
    from collections import Counter

    print(f"updated_at: {cat['updated_at']}, total: {cat['count']}")
    print("by kind:", dict(Counter(e["kind"] for e in cat["entries"])))
    print("by source:", dict(Counter(s for e in cat["entries"] for s in e["sources"])))
    for s in cat["sources"]:
        print(("OK  " if s["ok"] else "FAIL"), s["label"], "-", s["note"])
    return 0


def do_report() -> int:
    path = REPORT_DIR / f"{TODAY}.md"
    if not path.exists():
        files = sorted(REPORT_DIR.glob("*.md"))
        if not files:
            print("尚无报告，请先运行: python radar.py sync", file=sys.stderr)
            return 1
        path = files[-1]
    print(path.read_text(encoding="utf-8"))
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="free-token-radar: 本地免费 LLM API 额度情报目录")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("sync", help="拉取数据源并生成报告")
    sub.add_parser("report", help="打印最新报告")
    sub.add_parser("stats", help="数据概览")
    q = sub.add_parser("query", help="检索本地目录")
    q.add_argument("keyword")
    q.add_argument("--kind", choices=list(KIND_LABEL.keys()), default=None)
    q.add_argument("--limit", type=int, default=30)
    q.add_argument("--json", action="store_true")

    args = p.parse_args()
    if args.cmd == "sync":
        return do_sync()
    if args.cmd == "report":
        return do_report()
    if args.cmd == "stats":
        return do_stats()
    if args.cmd == "query":
        return do_query(args.keyword, args.kind, args.limit, args.json)
    p.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
