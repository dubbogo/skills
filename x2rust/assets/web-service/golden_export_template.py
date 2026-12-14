#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0 AND MIT
"""golden 导出脚本模板 —— 按实际项目替换 按项目填写 部分。

红线：
- NEVER 导入应用入口模块（lifespan 可能触发写副作用）；只 include 需要的 router。
- 进程内 TestClient，不启动服务、不开端口。
- 一个脚本同会话产出 golden + parity case + HTTP 原始响应快照。
- 只读；会写库的接口需在 case 里登记 ignore_fields 并同会话立即测试。

冻结基线（recordings）不归本模板写：回放用的基线由 `parity.sh` +
`record_parity_py.py record`（或 `testclient --promote`）写入并带 manifest.json。
本模板只把原始响应快照写到 output/golden-snapshots/ 供人工核对；
直接写冻结基线目录会让 check 报「基线文件缺失或被改动」，回放也会拒绝使用它。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from _config import asyncpg_engine_uri, parse_env_file

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

PY_REF = Path(os.environ["FSC_PY_REF"])
RS_ROOT = Path(os.environ["FSC_RS_ROOT"])
sys.path.insert(0, str(PY_REF))

# 按项目填写 换成项目实际的依赖 / router / 异常处理器
# from app.core.dependencies import get_db
# from app.core.exceptions import register_exception_handlers
# from app.<module>.router import router as target_router

GOLDEN = RS_ROOT / "crates/<crate>/tests/golden"
CASES = RS_ROOT / "crates/<crate>/tests/parity/cases/<batch>"
# 原始响应快照的临时落点；不是冻结基线目录。
# 必须落在 output/parity 之外：record_parity_py.pick_source 会把 output/parity 下
# 覆盖全部 case 的最新目录当成来源，这里的 <batch>_<name>.py.txt 正好满足条件却没有
# run.json，会让 record 选错目录后退出。
SNAPSHOTS = RS_ROOT / "output" / "golden-snapshots"

# (name, path, expected_status, purpose)
GOLDEN_DEFS: list[tuple[str, str, int, str]] = [
    # ("list_default", "/some/api", 200, "默认分页"),
    # ("list_bad_page", "/some/api?pageNum=0", 400, "分页校验"),
    # ("detail_404", "/some/api/999999", 404, "不存在"),
]

# 需要登录态 / 管理员的 case 单独列出，按最小范围覆盖依赖
PARITY_DEFS: list[tuple[str, str, int, str]] = [
    # ("no_token", "/some/secure/api", 401, "无 token -> 401"),
]


def read_cfg() -> dict:
    return parse_env_file(os.environ["FSC_ENV_FILE"])


def build_app() -> FastAPI:
    cfg = read_cfg()
    # 统一走 _config.asyncpg_engine_uri：保留 asyncpg 方言与 sslmode 等查询参数。
    # 直接用 .split("?")[0] 会丢掉 sslmode（asyncpg 回落到 prefer，TLS 不再强制），
    # 裸 postgres:// 还会让 SQLAlchemy 找不到方言插件。
    uri = asyncpg_engine_uri(cfg["DATABASE_URI"])
    factory = async_sessionmaker(create_async_engine(uri, pool_pre_ping=True), expire_on_commit=False)

    app = FastAPI()
    # app.include_router(target_router)
    # register_exception_handlers(app)   # 必须：否则 400/404 文案与生产不一致

    async def override_get_db():
        async with factory() as session:
            yield session

    # app.dependency_overrides[get_db] = override_get_db
    # 注意：无 token 401 的 case 不要覆盖鉴权依赖。
    return app


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def write_json(path: Path, obj) -> None:
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def raw_from_response(status: int, headers, body: bytes) -> bytes:
    """合成 curl -i 格式的原始字节，供 parity_diff.parse_raw 消费。

    body 传 `r.content`：`r.text` 会按字符集解码并把非法字节替换成 U+FFFD，
    录下的就不再是服务实际返回的内容（Rust 侧按字节录，两侧就会假不一致）。
    """
    # multi_items() 逐行保留重复头（如多条 Set-Cookie）；httpx 的 items() 会把它们拼成一行。
    lines = [f"HTTP/1.1 {status} OK"]
    for k, v in headers.multi_items():
        if k.lower() not in {"date", "server", "content-length", "connection", "keep-alive"}:
            lines.append(f"{k}: {v}")
    return ("\n".join(lines) + "\n\n").encode("utf-8") + body


def main() -> int:
    app = build_app()
    with TestClient(app, raise_server_exceptions=False) as client:
        for name, path, expected, _purpose in GOLDEN_DEFS:
            r = client.get(path)
            assert r.status_code == expected, f"{name}: 期望 {expected}，实际 {r.status_code} {r.text[:200]}"
            write_json(GOLDEN / f"<batch>_{name}.json", r.json())
            write_bytes(
                SNAPSHOTS / f"<batch>_{name}.py.txt",
                raw_from_response(r.status_code, r.headers, r.content),
            )
            # 快照只供人工核对；回放基线由 parity.sh + record_parity_py.py record
            # （或 testclient --promote）写入并带 manifest.json。
            write_json(CASES / f"<batch>_{name}.json", {
                "name": f"<batch>_{name}", "method": "GET", "path": path, "query": "",
                "headers": {}, "body": None, "expected_status": expected,
                "purpose": "golden 快照回放",
            })
            print(f"OK golden {name} status={expected}")

    for name, path, expected, purpose in PARITY_DEFS:
        write_json(CASES / f"{name}.json", {
            "name": name, "method": "GET", "path": path, "query": "",
            "headers": {}, "body": None, "expected_status": expected,
            "purpose": purpose,
        })
        print(f"OK case {name} expect={expected}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
