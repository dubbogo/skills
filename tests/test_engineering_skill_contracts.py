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


if __name__ == "__main__":
    unittest.main()
