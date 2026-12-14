# SPDX-License-Identifier: Apache-2.0
"""Keep the copyable Task Issue template aligned with the mandatory contract fields.

The contract lists the fields an Issue must carry, including the draft banner that stops
another agent from implementing an unapproved task. The template is what an analyst
actually fills in, so a field missing there is a field missing from every draft.
"""

import re
import unittest
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
CONTRACT = REPOSITORY / "task-issue" / "references" / "contract.md"
TEMPLATE = REPOSITORY / "task-issue" / "assets" / "task-issue.md"

FIELD = re.compile(r"^(?P<name>[^：\n]{2,12})：")


def contract_fields(text: str) -> list[str]:
    """The field names the contract's own template blocks require, in order."""
    names: list[str] = []
    for block in re.findall(r"```text\n(.*?)```", text, re.DOTALL):
        for line in block.splitlines():
            match = FIELD.match(line.strip())
            if match:
                name = match.group("name").strip()
                if name not in names:
                    names.append(name)
    return names


def missing_fields(template: str, required: list[str]) -> list[str]:
    """Contract fields with no `名称：` line of their own.

    Substring matching let a heading such as `## 执行状态与契约身份` stand in for the
    `状态：` field, so the draft gate could be deleted without failing the check.
    """
    return [name for name in required if not re.search(rf"(?m)^{re.escape(name)}：", template)]


class TaskIssueTemplateTest(unittest.TestCase):
    def test_the_contract_declares_fields(self):
        # The extraction itself must work, otherwise the check below would pass vacuously.
        self.assertTrue(contract_fields(CONTRACT.read_text(encoding="utf-8")))

    def test_the_template_carries_every_mandatory_contract_field(self):
        required = contract_fields(CONTRACT.read_text(encoding="utf-8"))
        template = TEMPLATE.read_text(encoding="utf-8")
        missing = missing_fields(template, required)
        self.assertEqual(missing, [], f"Task Issue 模板缺少契约强制字段：{missing}")

    def test_a_deleted_field_line_is_reported(self):
        # 删掉 `状态：` 行必须被捕获：标题里的「状态」不能顶替字段。
        required = contract_fields(CONTRACT.read_text(encoding="utf-8"))
        template = TEMPLATE.read_text(encoding="utf-8")
        without_status = re.sub(r"(?m)^状态：.*\n", "", template)
        self.assertIn("状态", missing_fields(without_status, required))

    def test_the_draft_banner_stays_in_the_template(self):
        # `禁止开工` is the line that keeps a coding agent from starting an unapproved task.
        template = TEMPLATE.read_text(encoding="utf-8")
        for name in ("状态", "原因", "禁止开工"):
            with self.subTest(field=name):
                self.assertRegex(template, rf"(?m)^{re.escape(name)}：")
        status = re.search(r"(?m)^状态：(.*)$", template)
        self.assertIsNotNone(status)
        self.assertIn("DRAFT / NOT STARTABLE", status.group(1))


if __name__ == "__main__":
    unittest.main()
