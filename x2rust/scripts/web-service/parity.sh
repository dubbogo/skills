#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0 AND MIT
# 用途：HTTP 双跑对照（Python / Rust），Web 服务专档的工具链；流程见
#       references/profiles/python-web-service/verification.md 与 contracts.md。
# 两种模式：
#   默认      —— 实时双跑：**用户明确确认启动 Python 服务之后**才执行，两侧都打。
#   --replay  —— 离线回放：Python 侧响应读 `output/parity/recordings/` 冻结基线
#                （由 scripts/record_parity_py.py record 生成），只打 Rust 侧；
#                无需启动 Python 服务、无需用户确认，Rust 反复改代码只跑这一条。
# 前置：Rust /health 200、本地库为 localhost、所有请求 --noproxy '*'（见 pitfalls.md）。
# 红线：默认只发 GET，非 GET case 须显式设置 FSC_ALLOW_WRITES=1 且只对隔离库执行；
#       原始响应写项目根的 output/parity/（已忽略，不提交）；任一侧未就绪立即失败。
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
PY=${FSC_PYTHON:-python3}
# 路径统一从一处导出：项目根优先取 FSC_RS_ROOT，脚本父目录只作未设时的兜底；解析结果
# 导出给本脚本调用的 Python 工具（check / fingerprint / diff），各步骤用同一个项目根。
RS_ROOT="${FSC_RS_ROOT:-$ROOT}"
export FSC_RS_ROOT="$RS_ROOT"
CASES="${FSC_CASES_DIR:-$RS_ROOT/${FSC_CRATE:-crates/app}/tests/parity/cases}"
PY_BASE=${FSC_PY_BASE:-"http://127.0.0.1:8000"}
RS_BASE=${FSC_RS_BASE:-"http://127.0.0.1:18080"}

REPLAY=0
SIDES="py rs"
if [ "${1:-}" = "--replay" ]; then REPLAY=1; SIDES="rs"; fi
RECORDED=${FSC_RECORDED_DIR:-"$RS_ROOT/output/parity/recordings"}
# 产物目录跟项目根走，不跟脚本父目录走：脚本放在别的 checkout 的 tools/scripts/ 下时，
# record_parity_py.py / testclient 读的是 <FSC_RS_ROOT>/output/parity，两边必须同址。
STAMP=$(date +%Y%m%d-%H%M%S)
if [ "$REPLAY" = "1" ]; then
  OUT="$RS_ROOT/output/parity/replay-$STAMP"
else
  OUT="$RS_ROOT/output/parity/$STAMP"
fi

if ! command -v "$PY" >/dev/null 2>&1; then
  echo "ERROR: 未找到 Python 解释器: ${PY}（可用 FSC_PYTHON 覆盖）" >&2
  exit 1
fi

# case 目录不存在就早失败：不要发完请求才在 diff 阶段报错。
if [ ! -d "$CASES" ]; then
  echo "ERROR: case 目录不存在: ${CASES}（检查 FSC_RS_ROOT / FSC_CASES_DIR / FSC_CRATE）" >&2
  exit 1
fi

echo "=== 0/2 预检 ==="
if [ "$REPLAY" = "1" ]; then
  echo "  模式：离线回放（Python 侧读冻结基线）"
  [ "${FSC_SKIP_CHECK:-0}" = "1" ] || "$PY" "$ROOT/scripts/record_parity_py.py" check || exit 1
  echo "  基线：$RECORDED"
else
  # FastAPI 默认不提供 /health，Python 侧用框架自带的 /openapi.json 探活；
  # Rust 侧用 /health 探活。见 pitfalls.md 与 verification.md。
  py_code=$(curl --noproxy '*' --max-time 10 -sS -o /dev/null -w '%{http_code}' "$PY_BASE/openapi.json" || true)
  if [ "$py_code" != "200" ]; then
    echo "ERROR: Python 服务未就绪（$PY_BASE/openapi.json -> ${py_code:-无响应}）。本次对比无效，不产出结果。" >&2
    exit 1
  fi
  echo "  Python $PY_BASE/openapi.json -> 200"
fi
rs_code=$(curl --noproxy '*' --max-time 10 -sS -o /dev/null -w '%{http_code}' "$RS_BASE/health" || true)
if [ "$rs_code" != "200" ]; then
  echo "ERROR: Rust 服务未就绪（$RS_BASE/health -> ${rs_code:-无响应}）。本次对比无效，不产出结果。" >&2
  exit 1
fi
echo "  Rust   $RS_BASE/health -> 200"

mkdir -p "$OUT"
# 契约指纹随 run 落盘：record --from-run 用它确认来源响应与当前 case 定义一致。
"$PY" "$ROOT/scripts/record_parity_py.py" fingerprint > "$OUT/run.json"
if [ "$REPLAY" = "1" ]; then
  # 只复制 manifest 列出的条目（基线目录可能残留历史文件，不能全量 glob）。
  "$PY" - "$RECORDED" "$OUT" <<'COPY'
import json, shutil, sys
from pathlib import Path
rec, out = Path(sys.argv[1]), Path(sys.argv[2])
m = json.loads((rec / "manifest.json").read_text(encoding="utf-8"))
for name in m["files"]:
    src = rec / f"{name}.py.txt"
    if not src.is_file():
        raise SystemExit(f"ERROR: 基线缺少 {src}")
    shutil.copyfile(src, out / f"{name}.py.txt")
print(f"  已加载 {len(m['files'])} 条冻结的 Python 响应")
COPY
fi
echo "=== 1/2 逐 case 请求 ==="
bad_status=0
for case_file in "$CASES"/*.json "$CASES"/*/*.json; do
  # 域归档后顶层可能无 .json：glob 不展开时为字面量路径，跳过。
  [ -f "$case_file" ] || continue
  # 用 \x1f（unit separator）分隔：空 query 不会被空白分词吞掉，body 里的 `|` 也不会错位。
  # name 直接拼成输出文件名、path 拼成请求 URL，两者都在这里校验；提取失败要能看到是哪个文件：
  # 非法 JSON / 非对象的 case 文件在这里就报错退出，而不是被当成「没有 case」。
  case_line=$("$PY" -c '
import json, os, re, sys
try:
    with open(sys.argv[1], encoding="utf-8") as f:
        d = json.load(f)
except (OSError, json.JSONDecodeError) as exc:
    sys.exit(f"ERROR: case 文件无法解析: {sys.argv[1]}（{exc}）")
if not isinstance(d, dict):
    sys.exit(f"ERROR: case 文件必须是 JSON 对象: {sys.argv[1]}")
name = d.get("name") or os.path.splitext(os.path.basename(sys.argv[1]))[0]
if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", name) or ".." in name:
    sys.exit(f"ERROR: case 名称非法: {name!r}（{sys.argv[1]}）；"
             "只允许字母、数字、点、下划线与连字符，且不能包含 ..")
sys.stdout.write("\x1f".join([name, d.get("query") or "", "" if d.get("expected_status") is None else str(d["expected_status"]), d.get("path") or "/", d.get("method") or "GET", json.dumps(d.get("body") if d.get("body") is not None else ""), "1" if d.get("multipart") else ""]) + "\n")
' "$case_file") || exit 1
  IFS=$'\x1f' read -r name query expected path method body mp <<< "$case_line"
  if [ -z "$expected" ]; then
    echo "ERROR: case $name 缺少 expected_status" >&2
    exit 1
  fi
  # path 会被拼到 base URL 后面：不以 / 开头就可能被当成 userinfo（@host），
  # 请求会发到别处；这里直接拒绝。
  case "$path" in
    /*) ;;
    *)
      echo "ERROR: case ${name} 的 path 必须以 / 开头（实际: ${path}）" >&2
      exit 1
      ;;
  esac
  case "$method" in
    GET) ;;
    *)
      if [ "${FSC_ALLOW_WRITES:-0}" != "1" ]; then
        echo "ERROR: case $name 使用非 GET 方法 ${method}；如确需对隔离库执行，显式设置 FSC_ALLOW_WRITES=1" >&2
        exit 1
      fi
      ;;
  esac
  if [ -n "$query" ]; then url_query="?$query"; else url_query=""; fi
  method_args=(-X "$method")
  header_args=()
  has_ct=0
  while IFS=$'\x1f' read -r hk hv; do
    if [ "$(printf '%s' "$hk" | tr 'A-Z' 'a-z')" = "content-type" ]; then
      has_ct=1
      if [ "$mp" = "1" ]; then
        echo "  WARN: $name 是 multipart case，忽略 case 声明的 Content-Type（boundary 由脚本生成）" >&2
        continue
      fi
    fi
    header_args+=(-H "$hk: $hv")
  done < <("$PY" -c '
import json, os, re, sys
with open(sys.argv[1], encoding="utf-8") as f:
    d = json.load(f)
unresolved = []
def expand(v):
    v = str(v)
    def repl(m):
        name = m.group(1)
        value = os.environ.get(name)
        if not value:
            unresolved.append(name)
        return value or ""
    v = re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", repl, v)
    if v.startswith("env:"):
        name = v[4:]
        value = os.environ.get(name)
        if not value:
            unresolved.append(name)
            return ""
        return value
    return v
for k, v in (d.get("headers") or {}).items():
    value = expand(v)
    if value:
        sys.stdout.write(f"{k}\x1f{value}\n")
case_name = d.get("name") or os.path.basename(sys.argv[1])
for var in dict.fromkeys(unresolved):
    print(f"WARN: case {case_name} 引用的环境变量 {var} 未设置或为空串；该值按空串展开，"
          "若整个头为空则该头被省略（不发送），否则以空凭据发出；"
          "鉴权 / 租户类头会退化成默认路径，两侧都可能返回 200。", file=sys.stderr)
' "$case_file")
  # multipart 生成器的退出码有语义：0 = multipart，3 = 回落 JSON body，
  # 其它 = 生成失败。失败不能当成「不是 multipart」，否则请求会静默变成空 body。
  mp_err="$OUT/${name}.multipart.err"
  mp_rc=0
  ct=$("$PY" "$ROOT/scripts/parity_multipart.py" "$case_file" "$OUT/${name}.body" 2>"$mp_err") || mp_rc=$?
  if [ "$mp_rc" -ne 0 ] && [ "$mp_rc" -ne 3 ]; then
    echo "ERROR: case ${name} 生成 multipart body 失败（parity_multipart.py 退出码 ${mp_rc}）" >&2
    if [ -s "$mp_err" ]; then cat "$mp_err" >&2; fi
    exit 1
  fi
  rm -f "$mp_err"
  if [ "$mp_rc" -eq 0 ]; then
    method_args+=(-H "content-type: $ct")
    method_args+=(--data-binary "@$OUT/${name}.body")
  elif [ -n "$body" ] && [ "$body" != '""' ]; then
    [ "$has_ct" = 1 ] || method_args+=(-H "content-type: application/json")
    method_args+=(-d "$body")
  fi
  for side in $SIDES; do
    if [ "$side" = py ]; then base=$PY_BASE; else base=$RS_BASE; fi
    curl --noproxy '*' --max-time 10 -sS -i "${method_args[@]}" \
      ${header_args[@]+"${header_args[@]}"} \
      "$base$path$url_query" > "$OUT/${name}.${side}.txt"
    got=$(awk 'NR==1 {print $2}' "$OUT/${name}.${side}.txt")
    if [ "$got" != "$expected" ]; then
      echo "  WARN: $name $side status=${got}，期望 $expected" >&2
      bad_status=1
    fi
  done
  echo "  $name (expect $expected) saved"
done

echo "=== 2/2 归一化 diff ==="
set +e
"$PY" "$ROOT/scripts/parity_diff.py" "$OUT" | tee "$OUT/diff.md"
rc=${PIPESTATUS[0]}
set -e
if [ "$rc" = 0 ] && [ "$bad_status" = 1 ]; then rc=1; fi
if [ "$REPLAY" = "1" ]; then echo "模式: 离线回放（Python 侧冻结基线）"; else echo "模式: 实时双跑"; fi
echo "原始响应与 diff.md: ${OUT}（已忽略，不提交）"
exit "$rc"
