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
import urllib.request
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
}

# 合并同名条目时主字段的可信度优先级（越靠前越优先）
PRIORITY = [
    "token-fbi",
    "free-llm-intel",
    "ai-freebie-radar",
    "ai-welfare-hub-apis",
    "ai-welfare-hub-sites",
    "ai-coding-welfare",
]

KIND_LABEL = {
    "official": "官方API/平台",
    "relay": "商业中转站",
    "community": "公益站",
    "activity": "活动/积分",
    "tool": "客户端/工具",
}


# ---------------------------------------------------------------- fetch ----


def fetch_json(url: str, retries: int = 2, timeout: int = 40):
    last = None
    for i in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "free-token-radar/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"fetch failed: {url}: {last}")


# ---------------------------------------------------------- normalizers ----


def norm_key(name: str) -> str:
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", (name or "").lower())


def as_date(s):
    if isinstance(s, str) and re.match(r"^\d{4}-\d{2}-\d{2}", s):
        return s[:10]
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
    return {
        "uid": uid or norm_key(name),
        "name": name.strip(),
        "kind": kind,
        "summary": clean(summary),
        "free_tier": clean(free_tier),
        "url": url or "",
        "signup_url": signup_url or "",
        "expires": as_date(expires),
        "status": status or "active",
        "verified": as_date(verified),
        "tags": [t for t in (tags or []) if t],
        "sources": [source] if source else [],
    }


def norm_token_fbi(data: dict) -> tuple[list[dict], list[dict]]:
    out = []
    for it in data.get("items", []):
        cat = it.get("category") or ""
        kind = {"model": "official", "event": "activity", "tool": "tool"}.get(cat, "official")
        ft = it.get("free_type") or ""
        quota = clean(it.get("quota"), 300)
        validity = as_date(it.get("validity"))
        status = "active"
        if validity and validity < TODAY:
            status = "expired"
        out.append(
            entry(
                name=it.get("name") or "",
                kind=kind,
                summary=it.get("note") or quota,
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


def norm_freebie_radar(data: dict) -> tuple[list[dict], list[dict]]:
    out = []
    for it in data.get("data", []):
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
                uid="radar:" + str(it.get("id")),
            )
        )
    return out, []


def norm_hub_apis(data: dict) -> tuple[list[dict], list[dict]]:
    out = []
    for it in data.get("providers", []):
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
    for it in data.get("sites", []):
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
    for row in data.get("items", []):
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


NORMALIZERS = {
    "free-llm-intel": norm_intel_changes,
    "token-fbi": norm_token_fbi,
    "ai-freebie-radar": norm_freebie_radar,
    "ai-welfare-hub-apis": norm_hub_apis,
    "ai-welfare-hub-sites": lambda d: norm_sites(d, "ai-welfare-hub-sites"),
    "ai-coding-welfare": lambda d: norm_sites(d, "ai-coding-welfare"),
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
        if primary.get("status") != "active" and secondary.get("status") == "active":
            primary["status"] = "active"
        for s in e["sources"]:
            if s not in primary["sources"]:
                primary["sources"].append(s)
        for t in e["tags"]:
            if t and t not in primary["tags"]:
                primary["tags"].append(t)
        by_uid[uid] = primary
    return sorted(by_uid.values(), key=lambda x: (x["kind"], x["name"].lower()))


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


def do_sync() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SNAP_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    all_entries: list[dict] = []
    all_changes: list[dict] = []
    status: list[dict] = []
    ok_count = 0

    for sid, cfg in SOURCES.items():
        try:
            data = fetch_json(cfg["url"])
            (RAW_DIR / f"{sid}.json").write_text(
                json.dumps(data, ensure_ascii=False), encoding="utf-8"
            )
            entries, changes = NORMALIZERS[sid](data)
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
            status.append(
                {
                    "source": sid,
                    "label": cfg["label"],
                    "ok": False,
                    "count": 0,
                    "note": str(e)[:120],
                }
            )
            print(f"[fail] {sid}: {e}")

    if ok_count == 0:
        print("所有数据源均失败，保留旧目录不变。", file=sys.stderr)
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

    catalog = {
        "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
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


def build_report(catalog: dict, prev: dict | None) -> str:
    entries = catalog["entries"]
    changes = catalog["changes"]
    today = datetime.date.fromisoformat(TODAY)
    lines: list[str] = []
    a = lines.append

    a(f"# 免费 Token 情报 · {TODAY}")
    a("")
    a(
        f"> 数据更新: {catalog['updated_at']} · 目录 {len(entries)} 条 · 数据源 {sum(1 for s in catalog['sources'] if s['ok'])}/{len(catalog['sources'])} 正常"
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
        if e.get("status") != "active" or not e.get("expires"):
            continue
        try:
            d = datetime.date.fromisoformat(e["expires"])
        except ValueError:
            continue
        if today <= d <= today + datetime.timedelta(days=7):
            expiring.append((d, e))
    expiring.sort()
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
    sites = [e for e in entries if e["kind"] in ("relay", "community") and e.get("free_tier")]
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
    print(
        f"# 检索「{kw}」· {len(hits)} 条" + (f"（显示前 {limit} 条）" if len(hits) > limit else "")
    )
    print()
    print("| 名称 | 类型 | 免费额度 | 摘要 | 入口 |")
    print("|---|---|---|---|---|")
    for e in hits[:limit]:
        print(
            table_row(
                [
                    e["name"],
                    KIND_LABEL.get(e["kind"], e["kind"]),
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
