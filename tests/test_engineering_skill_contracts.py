# SPDX-License-Identifier: Apache-2.0

import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = {
    "task-issue": {
        "references": ("specifications.md", "delivery.md", "inputs.md"),
        "triggers": ("Task Issue", "需求核实", "拆单", "任务契约"),
        "anchors": ("交付终点", "references/delivery.md"),
    },
    "cross-debate": {
        "references": ("provenance.md",),
        "triggers": ("多观点比较", "辩论", "交叉质询"),
        "anchors": ("分发立场任务前先固定共享比较维度", "汇总前按参与方、模型家族和内容指纹去重"),
    },
    "review-prs": {
        "references": ("protocol/00-scope.md", "protocol/02-diff.md"),
        "triggers": ("reviewing a GitHub pull request", "PR 审查", "复审"),
        "anchors": ("R21",),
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

        debate = (ROOT / "cross-debate" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("分发立场任务前先固定共享比较维度", debate)
        self.assertIn("汇总前按参与方、模型家族和内容指纹去重", debate)


if __name__ == "__main__":
    unittest.main()
