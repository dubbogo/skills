# SPDX-License-Identifier: Apache-2.0

import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = {
    "add-tests": {
        "references": ("test-design.md", "provenance.md"),
        "triggers": ("补测试", "回归测试", "add tests", "test coverage"),
        "anchors": ("高覆盖率不能证明行为正确", "必须先证明会在错误实现上失败"),
    },
    "debug-system": {
        "references": ("debugging.md", "provenance.md"),
        "triggers": ("根因", "CI 失败", "debug", "troubleshoot"),
        "anchors": (
            "找到最早偏离正确行为的原始触发点",
            "排队、运行中、缺失或无权读取的日志都不是成功",
        ),
    },
    "review-security": {
        "references": ("checklists.md", "provenance.md"),
        "triggers": ("安全审查", "威胁模型", "security review", "threat model"),
        "anchors": (
            "扫描器命中、危险 API、缺少测试或最佳实践差异不自动构成 Finding",
            "安全审查默认只读",
        ),
    },
    "skill-authoring": {
        "references": ("evaluation.md", "provenance.md"),
        "triggers": ("编写技能", "技能评估", "skill evaluation"),
        "anchors": ("创建或修改技能前必须建立可重复的 baseline", "默认只读分析"),
    },
    "mcp-builder": {
        "references": ("design.md", "provenance.md"),
        "triggers": ("构建 MCP", "MCP server", "build MCP"),
        "anchors": ("不要提供任意上游调用的通用隧道", "outcome_unknown"),
    },
}


class EngineeringSkillContractTests(unittest.TestCase):
    def test_packages_have_independent_entrypoints_and_ui_routing(self):
        for name, contract in PACKAGES.items():
            with self.subTest(package=name):
                package = ROOT / name
                entry = package / "SKILL.md"
                text = entry.read_text(encoding="utf-8")
                metadata = yaml.safe_load(text.split("---", 2)[1])
                self.assertEqual(metadata["name"], name)
                self.assertEqual(metadata["license"], "Apache-2.0")
                for trigger in contract["triggers"]:
                    self.assertIn(trigger, metadata["description"])
                for anchor in contract["anchors"]:
                    self.assertIn(anchor, text)
                for routed in contract.get("routes", ()):
                    self.assertIn(f"`{routed}`", text)
                ui = yaml.safe_load(
                    (package / "agents" / "openai.yaml").read_text(encoding="utf-8")
                )
                self.assertIs(ui["policy"]["allow_implicit_invocation"], True)
                self.assertIn(f"${name}", ui["interface"]["default_prompt"])
                self.assertEqual(
                    (package / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes()
                )
                for reference in contract["references"]:
                    self.assertTrue((package / "references" / reference).is_file())

    def test_new_packages_do_not_embed_external_repository_provenance(self):
        forbidden = (
            "context-engineering-kit",
            "common-skills",
            "multi-ai-delegation",
            "claude-skills",
            "council-of-high-intelligence",
            "neolabhq",
            "warpdotdev",
            "MehrdadNsr",
            "Magnus-Gille",
            "0xNyk",
            "协议改进",
        )
        for name in PACKAGES:
            with self.subTest(package=name):
                for path in (ROOT / name).rglob("*.md"):
                    text = path.read_text(encoding="utf-8")
                    for token in forbidden:
                        self.assertNotIn(token, text, path)

    def test_review_docs_covers_feature_documentation_and_impact(self):
        package = ROOT / "review-docs"
        text = (package / "SKILL.md").read_text(encoding="utf-8")
        metadata = yaml.safe_load(text.split("---", 2)[1])
        for trigger in ("功能文档", "使用指南", "技术说明", "documentation"):
            self.assertIn(trigger, metadata["description"])
        for anchor in (
            "不是每个代码变更都需要文档",
            "源码或规格只能证明意图或实现",
            "构建和链接检查不能替代这次读者走查",
        ):
            self.assertIn(anchor, text)
        design = (package / "references" / "content-design.md").read_text(encoding="utf-8")
        for anchor in ("文档影响清单", "可用性与发布证据", "视觉证据", "最多重新采集一次"):
            self.assertIn(anchor, design)

    def test_followup_workflows_cover_spec_recovery_and_dedup_boundaries(self):
        task_spec = (ROOT / "task-issue" / "references" / "specifications.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("每项适用需求与 non-goal 都要有处置", task_spec)
        self.assertIn("保持 `DRAFT / NOT STARTABLE`", task_spec)

        task_delivery = (ROOT / "task-issue" / "references" / "delivery.md").read_text(
            encoding="utf-8"
        )
        for token in (
            "## 终点就是停止条件",
            "## 工作区与提交边界",
            "用户点名的终点只覆盖到达该终点所需且已明确授权的动作",
            "自动发现不授予 commit、push、merge、rebase、deploy 或清理权限",
            "未提交的 `local` 交付用 base SHA",
        ):
            self.assertIn(token, task_delivery)
        task_entry = (ROOT / "task-issue" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/delivery.md", task_entry)
        self.assertIn(
            "交付终点（local / commit / PR / merge / verified-production）与到达后的停止边界",
            (ROOT / "task-issue" / "assets" / "task-issue.md").read_text(encoding="utf-8"),
        )

        review = (ROOT / "review-prs" / "references" / "protocol" / "02-diff.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("`satisfied` 同时需要实现与条目对应的验收证据", review)
        self.assertIn("R20 证明变更单元已审，R21 证明规格条款已对账", review)

        web = (ROOT / "web-ai-review" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("pilot 失败时停止该路后续发送", web)
        self.assertIn("Head 或分片清单变化时另建新 run", web)
        self.assertIn("返回 JSON 应原样带回 `run_id`、`chunk_id` 与 `chunk_sha256`", web)
        prompts = (ROOT / "web-ai-review" / "references" / "prompts.md").read_text(encoding="utf-8")
        self.assertIn('"chunk_sha256"', prompts)
        self.assertIn("本地同时核对返回的 `run_id`、`chunk_id` 与 `chunk_sha256`", prompts)

        debate = (ROOT / "cross-debate" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("分发立场任务前先固定共享比较维度", debate)
        self.assertIn("汇总前按参与方、模型家族和内容指纹去重", debate)


if __name__ == "__main__":
    unittest.main()
