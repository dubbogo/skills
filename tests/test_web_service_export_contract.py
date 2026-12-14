# SPDX-License-Identifier: Apache-2.0
"""Check export_contract.py field order against the order Pydantic 2 serializes.

Each expected list was taken from `list(Model.model_fields)` under Pydantic 2 for the
same class definitions; the script itself only parses source and never imports Pydantic.
"""

import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "x2rust"
    / "scripts"
    / "web-service"
    / "export_contract.py"
)


class ExportContractFieldOrderTest(unittest.TestCase):
    def export(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = root / "py" / "app"
            app.mkdir(parents=True)
            for name, source in files.items():
                (app / name).write_text(textwrap.dedent(source), encoding="utf-8")
            (root / "rs").mkdir()
            env = {
                **os.environ,
                "FSC_RS_ROOT": str(root / "rs"),
                "FSC_PY_REF": str(root / "py"),
                "PYTHONUTF8": "1",
                "PYTHONDONTWRITEBYTECODE": "1",
            }
            env.pop("FSC_CRATE", None)
            env.pop("FSC_PY_APP", None)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "export"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            data = json.loads((root / "rs" / "output" / "contract.json").read_text("utf-8"))
        return {key: [f["name"] for f in fields] for key, fields in data["models"].items()}

    def test_multiple_bases_follow_reversed_mro(self):
        models = self.export(
            {
                "s.py": """
                from pydantic import BaseModel
                class UserBase(BaseModel):
                    id: int
                    name: str
                class AuditMixin(BaseModel):
                    created_at: str
                class UserOut(AuditMixin, UserBase):
                    email: str
                """
            }
        )
        self.assertEqual(models["s.py::UserOut"], ["id", "name", "created_at", "email"])

    def test_diamond_lists_shared_base_once_and_first(self):
        models = self.export(
            {
                "s.py": """
                from pydantic import BaseModel
                class Base(BaseModel):
                    id: int
                class A(Base):
                    a: int
                class B(Base):
                    b: int
                class C(A, B):
                    c: int
                class M1(BaseModel):
                    m1: int
                class M2(BaseModel):
                    m2: int
                class D(M1, M2, A):
                    d: int
                """
            }
        )
        self.assertEqual(models["s.py::C"], ["id", "b", "a", "c"])
        self.assertEqual(models["s.py::D"], ["id", "a", "m2", "m1", "d"])

    def test_redeclared_field_keeps_base_position(self):
        models = self.export(
            {
                "s.py": """
                from pydantic import BaseModel
                class P(BaseModel):
                    x: int
                    y: int
                class Q(P):
                    x: str
                    z: int
                """
            }
        )
        self.assertEqual(models["s.py::Q"], ["x", "y", "z"])

    def test_base_from_another_module(self):
        models = self.export(
            {
                "base.py": """
                from pydantic import BaseModel
                class Timestamped(BaseModel):
                    created_at: str
                """,
                "user.py": """
                from .base import Timestamped
                class UserOut(Timestamped):
                    id: int
                """,
            }
        )
        self.assertEqual(models["user.py::UserOut"], ["created_at", "id"])


class ExportContractPythonDirTest(unittest.TestCase):
    """Python 业务代码目录不一定是 app/：FSC_PY_APP 可覆盖，扫不到文件必须报错。"""

    MODEL = """
    from pydantic import BaseModel
    class Item(BaseModel):
        id: int
    """

    def run_export(self, files, py_app="app", fsc_py_app=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = root / "py" / py_app
            app.mkdir(parents=True)
            for name, source in files.items():
                (app / name).write_text(textwrap.dedent(source), encoding="utf-8")
            (root / "rs").mkdir()
            env = {
                **os.environ,
                "FSC_RS_ROOT": str(root / "rs"),
                "FSC_PY_REF": str(root / "py"),
                "PYTHONUTF8": "1",
                "PYTHONDONTWRITEBYTECODE": "1",
            }
            env.pop("FSC_CRATE", None)
            env.pop("FSC_PY_APP", None)
            if fsc_py_app is not None:
                env["FSC_PY_APP"] = str(root / "py" / fsc_py_app)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "export"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
                check=False,
            )
            contract = root / "rs" / "output" / "contract.json"
            data = json.loads(contract.read_text("utf-8")) if contract.is_file() else None
        return result, data

    def test_default_app_dir_missing_is_not_a_silent_zero_model_export(self):
        # 代码不在 app/ 下时，默认路径不存在必须报错，不能「扫 0 个 .py」还返回 0。
        result, data = self.run_export({"m.py": self.MODEL}, py_app="src/pkg")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Python 代码目录不存在", result.stderr)
        self.assertIsNone(data)

    def test_py_app_override_points_at_the_package_directory(self):
        result, data = self.run_export({"m.py": self.MODEL}, py_app="src/pkg", fsc_py_app="src/pkg")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(list(data["models"]), ["m.py::Item"])
        self.assertEqual(data["source_files"], 1)

    def test_missing_python_dir_fails(self):
        result, data = self.run_export({"m.py": self.MODEL}, fsc_py_app="nope")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Python 代码目录不存在", result.stderr)
        self.assertIsNone(data)

    def test_python_dir_without_python_files_fails(self):
        result, data = self.run_export({}, py_app="empty", fsc_py_app="empty")
        self.assertEqual(result.returncode, 1)
        self.assertIn("没有 .py 文件", result.stderr)
        self.assertIsNone(data)


class ExportContractRustDiffTest(unittest.TestCase):
    """Rust struct 侧：关键字字段名、serde rename、同名歧义。"""

    PY_ITEM = """
    from pydantic import BaseModel
    class Item(BaseModel):
        id: int
        type: str
        code: str
    """

    def diff(self, rust_files, py_files=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            app = root / "py" / "app"
            app.mkdir(parents=True)
            for name, source in (py_files or {"m.py": self.PY_ITEM}).items():
                (app / name).write_text(textwrap.dedent(source), encoding="utf-8")
            domain = root / "rs" / "crates" / "app" / "src" / "domain"
            domain.mkdir(parents=True)
            for name, source in rust_files.items():
                (domain / name).write_text(textwrap.dedent(source), encoding="utf-8")
            env = {
                **os.environ,
                "FSC_RS_ROOT": str(root / "rs"),
                "FSC_PY_REF": str(root / "py"),
                "PYTHONUTF8": "1",
                "PYTHONDONTWRITEBYTECODE": "1",
            }
            env.pop("FSC_CRATE", None)
            env.pop("FSC_PY_APP", None)
            for args in (["export"], ["diff"]):
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), *args],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env=env,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_keyword_field_is_not_dropped(self):
        out = self.diff(
            {
                "a.rs": """
                pub struct Item {
                    pub id: i32,
                    pub r#type: String,
                    pub code: String,
                }
                """
            }
        )
        self.assertIn("字段序完全一致：1", out)
        self.assertNotIn("字段序不同：1", out)
        self.assertNotIn("Rust 侧缺少 Python 字段：1", out)

    def test_serde_rename_is_the_contract_name(self):
        out = self.diff(
            {
                "a.rs": """
                pub struct Item {
                    pub id: i32,
                    pub r#type: String,
                    #[serde(rename = "code")]
                    pub code_value: String,
                }
                """
            }
        )
        self.assertIn("字段序完全一致：1", out)
        self.assertNotIn("字段序不同：1", out)

    def test_serde_rename_after_a_default_function_is_used(self):
        out = self.diff(
            {
                "a.rs": """
                pub struct Item {
                    pub id: i32,
                    #[serde(default = "default_type()", rename = "type")]
                    pub kind: String,
                    pub code: String,
                }
                """
            }
        )
        self.assertIn("字段序完全一致：1", out)
        self.assertNotIn("字段序不同：1", out)

    def test_commented_serde_rename_is_ignored(self):
        out = self.diff(
            {
                "a.rs": """
                pub struct Item {
                    pub id: i32,
                    // #[serde(rename = "type")]
                    pub kind: String,
                    pub code: String,
                }
                """
            }
        )
        self.assertNotIn("字段序完全一致：1", out)
        self.assertIn("Rust 侧缺少 Python 字段", out)

    def test_private_field_rename_does_not_leak(self):
        out = self.diff(
            {
                "a.rs": """
                pub struct Item {
                    pub id: i32,
                    #[serde(rename = "internal")]
                    secret: u32,
                    pub r#type: String,
                    pub code: String,
                }
                """
            }
        )
        self.assertIn("字段序完全一致：1", out)
        self.assertNotIn("internal", out)

    def test_same_name_in_two_files_is_reported_as_ambiguous(self):
        out = self.diff(
            {
                "a.rs": """
                pub struct Item {
                    pub id: i32,
                    pub r#type: String,
                }
                """,
                "b.rs": """
                pub struct Item {
                    pub code: String,
                }
                """,
            }
        )
        self.assertIn("同名 Rust struct 不唯一（按歧义跳过）：1", out)
        self.assertIn("字段序完全一致：0", out)


if __name__ == "__main__":
    unittest.main()
