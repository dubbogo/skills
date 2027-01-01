# SPDX-License-Identifier: Apache-2.0
"""Check the cross-skill governance pages against what they index."""

import re
import unittest
from pathlib import Path

from scripts.validate import skill_entrypoints

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
AUTHORIZATION = DOCS / "authorization.md"
LAYERS = DOCS / "knowledge-layers.md"

# 索引行形如 `| 名称 | [标签](相对路径) | `必须逐字存在的原句` |`。
ROW = re.compile(r"^\| ([^|]+?) \| \[[^\]]+\]\(([^)]+)\) \| `([^`]+)` \|\s*$", re.M)

# 判定表的数据行形如 `| 动作 | 默认判定 | 依据 |`；第一格是动作，第二格是判定。
MATRIX_ROW = re.compile(r"^\| ([^|]+?) \| ([^|]+?) \|", re.M)

# 判定只允许这三种写法。空白格不算「没写」而是「没决定」，读起来比错误的默认更像允许，
# 所以第二格为空、或换成「视情况」「待定」这类措辞时必须失败。
MATRIX_VERDICTS = ("允许", "需明确授权", "禁止")

# 判定表必须覆盖的动作。少一行就少一类动作的默认判定，而空白比错误的默认更容易被读成「允许」。
REQUIRED_ACTIONS = (
    "读取公开资料与当前快照",
    "本地静态检查与测试",
    "修改本机配置",
    "改用其他来源的凭据",
    "创建 Issue、发布 PR 行内评论",
    "发布 PR Conversation 总结",
    "向用户已登录的网页 AI 账号发送辩论输入",
    "向网页 AI 账号发送 PR diff",
    "Resolve / Unresolve 评论线程",
    "commit / push / merge / rebase / close / deploy",
    "修改被审查或被迁移的目标仓库源码与配置",
)


def index_rows(page):
    """Read the `名称 | 位置 | 原句` rows of a governance page."""
    return [
        (name.strip(), target, anchor)
        for name, target, anchor in ROW.findall(page.read_text(encoding="utf-8"))
    ]


class GovernancePageTests(unittest.TestCase):
    def test_authorization_indexes_every_package(self):
        indexed = {name for name, _, _ in index_rows(AUTHORIZATION)}
        packages = {entry.parent.name for entry in skill_entrypoints(ROOT)}
        self.assertEqual(packages, indexed, "授权索引必须与包清单一对一")

    def test_authorization_anchors_still_exist(self):
        for name, target, anchor in index_rows(AUTHORIZATION):
            with self.subTest(package=name):
                source = (DOCS / target).resolve()
                self.assertTrue(source.is_file(), f"{name}: {target} 不存在")
                self.assertIn(
                    anchor,
                    source.read_text(encoding="utf-8"),
                    f"{name}: {target} 已不再包含该授权表述，先改索引再改包",
                )

    def test_authorization_matrix_keeps_required_actions(self):
        # 只看索引之前的判定表：索引行里也有「创建 Issue」字样，混在一起会让缺失的行读成存在。
        matrix = AUTHORIZATION.read_text(encoding="utf-8").split("## 各包现行表述")[0]
        rows = {action.strip(): verdict.strip() for action, verdict in MATRIX_ROW.findall(matrix)}
        for action in REQUIRED_ACTIONS:
            with self.subTest(action=action):
                # 只看「整格是这张表的一行」：正文段落里提到这个动作，不等于表里给了判定。
                verdict = next(
                    (value for label, value in rows.items() if label.startswith(action)),
                    None,
                )
                self.assertIsNotNone(verdict, f"判定表缺少动作行：{action}")
                self.assertIn(
                    verdict,
                    MATRIX_VERDICTS,
                    f"{action} 的默认判定必须是 {'/'.join(MATRIX_VERDICTS)} 之一，"
                    "空白或「视情况」会被读成允许",
                )

    def test_layer_anchors_still_exist(self):
        rows = index_rows(LAYERS)
        self.assertTrue(rows, "知识分层页的落点索引为空")
        for name, target, anchor in rows:
            with self.subTest(topic=name):
                source = (DOCS / target).resolve()
                self.assertTrue(source.is_file(), f"{name}: {target} 不存在")
                self.assertIn(anchor, source.read_text(encoding="utf-8"))

    def test_layer_precedence_and_gates_stay_declared(self):
        text = LAYERS.read_text(encoding="utf-8")
        for token in (
            "当轮用户指令",
            "已晋升为规则的稳定结论",
            "K1",
            "K3",
            "K5",
        ):
            self.assertIn(token, text)

    def test_readmes_link_both_pages(self):
        for name in ("README.md", "README_CN.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            for page in ("docs/authorization.md", "docs/knowledge-layers.md"):
                self.assertIn(page, text, f"{name} 缺少到 {page} 的入口")


if __name__ == "__main__":
    unittest.main()
