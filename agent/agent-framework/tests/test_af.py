import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FW_SRC = Path(__file__).resolve().parent.parent


def run_git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class AfTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="af-test-"))
        self.fw = self.tmp / "agent-framework"
        (self.fw / "scripts").mkdir(parents=True)
        (self.fw / "templates").mkdir(parents=True)
        shutil.copy2(FW_SRC / "scripts" / "af", self.fw / "scripts" / "af")
        (self.fw / "scripts" / "af").chmod(0o755)
        shutil.copy2(FW_SRC / "templates" / "plan.md", self.fw / "templates" / "plan.md")
        (self.fw / "AGENTS.md").write_text("# test rules\n", encoding="utf-8")

        self.proj = self.tmp / "proj"
        self.proj.mkdir()
        (self.proj / "src.txt").write_text("v1\n", encoding="utf-8")
        run_git(self.proj, "init", "-q")
        run_git(self.proj, "config", "user.email", "test@example.com")
        run_git(self.proj, "config", "user.name", "tester")
        run_git(self.proj, "add", ".")
        run_git(self.proj, "commit", "-qm", "init")

        (self.fw / "projects").mkdir()
        (self.fw / "projects" / "test.yml").write_text(
            f"""name: test
path: {self.proj}
git_root: {self.proj}
profile: test
required_layers: [L1]
commands:
  L1: python3 -c "print('ok')"
  L2: python3 -c "import time; time.sleep(2)"
forbidden_paths:
  - secret/**
sensitive_paths: []
state_dir: {self.fw / 'state' / 'test'}
""", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def af(self, *args):
        return subprocess.run([sys.executable, str(self.fw / "scripts" / "af"), *args],
                              cwd=self.fw, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT)

    def _req_dir(self, req="REQ-20260909-01"):
        return self.fw / "state" / "test" / req

    def _write_plan(self, req="REQ-20260909-01", evidence=True):
        block = f"""# 计划与验收 {req}（test）

## 任务

- [ ] **T01** 做一个可验证改动
  - 判定证据：`af verify test L1 --req {req}` → 通过
  - 只改：`src.txt`
  - 依据：单测

## 已知缺口

- [ ] G01 暂无
"""
        if not evidence:
            block = block.replace("  - 判定证据：`af verify test L1 --req " + req + "` → 通过\n", "")
        (self._req_dir(req) / "plan.md").write_text(block, encoding="utf-8")

    def _write_checkpoint(self, req="REQ-20260909-01", conclusion="部分通过"):
        (self._req_dir(req) / "checkpoints" / "T01.md").write_text(
            f"""# Checkpoint T01

- 结论：**{conclusion}**

## 改了什么

- src.txt

## 怎么验的

af verify

## 验证边界

- 已验证：L1；未验证：无

## 剩余风险

- 无

## 下一步

- 无
""", encoding="utf-8")

    def test_new_does_not_overwrite_plan_on_force(self):
        req = "REQ-20260909-01"
        r = self.af("new", req, "test")
        self.assertEqual(r.returncode, 0, r.stdout)
        plan = self._req_dir(req) / "plan.md"
        self.assertTrue(plan.exists())
        plan.write_text("my plan", encoding="utf-8")
        r = self.af("new", "--force", req, "test")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(plan.read_text(encoding="utf-8"), "my plan")

    def test_gate_requires_required_layer_and_latest_evidence_pass(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        self._write_checkpoint(req)
        r = self.af("gate", "test", "--req", req)
        self.assertEqual(r.returncode, 1, r.stdout)  # no evidence
        r = self.af("verify", "test", "L1", "--req", req)
        self.assertEqual(r.returncode, 0, r.stdout)
        r = self.af("gate", "test", "--req", req)
        self.assertEqual(r.returncode, 0, r.stdout)
        # 最新一份证据失败时不能被旧通过证据覆盖
        ck = self._req_dir(req) / "checkpoints"
        (ck / "T01-L1-99999999-999999.md").write_text(
            "# 验收证据 test L1\n\n- 结论: 未通过\n", encoding="utf-8")
        r = self.af("gate", "test", "--req", req)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("最新 L1 证据不是通过", r.stdout)

    def test_signoff_refuses_partial_without_flag(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        self._write_checkpoint(req, conclusion="部分通过")
        self.af("verify", "test", "L1", "--req", req)
        self.assertEqual(self.af("gate", "test", "--req", req).returncode, 0)
        plan = self._req_dir(req) / "plan.md"
        r = self.af("signoff", "test", "--req", req)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("- [ ] **T01**", plan.read_text(encoding="utf-8"))
        r = self.af("signoff", "test", "--req", req, "--allow-partial")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("- [x] **T01**", plan.read_text(encoding="utf-8"))

    def test_gate_requires_checkpoint_required_sections(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        ck = self._req_dir(req) / "checkpoints"
        ck.mkdir(parents=True, exist_ok=True)
        (ck / "T01.md").write_text("- 结论：通过\n", encoding="utf-8")
        self.af("verify", "test", "L1", "--req", req)
        r = self.af("gate", "test", "--req", req)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("checkpoint 缺少必填段", r.stdout)

    def test_lint_checks_required_fields(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req, evidence=False)
        r = self.af("lint", "test", "--req", req)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("缺少字段", r.stdout)
        self._write_plan(req, evidence=True)
        r = self.af("lint", "test", "--req", req)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_block_writes_gap_and_checkpoint(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        r = self.af("block", "test", "--req", req, "--reason", "等待 SIT 环境")
        self.assertEqual(r.returncode, 0, r.stdout)
        plan = (self._req_dir(req) / "plan.md").read_text(encoding="utf-8")
        self.assertIn("BLOCKED-", plan)
        self.assertIn("等待 SIT 环境", plan)
        self.assertTrue(list((self._req_dir(req) / "checkpoints").glob("T01-blocked-*.md")))

    def test_verify_timeout_fails_and_records(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        r = self.af("verify", "test", "L2", "--req", req, "--timeout", "1")
        self.assertEqual(r.returncode, 1, r.stdout)
        md = sorted((self._req_dir(req) / "checkpoints").glob("T01-L2-*.md"))[-1]
        text = md.read_text(encoding="utf-8")
        self.assertIn("结论: 未通过", text)
        self.assertIn("超时", text)

    def test_verify_rejects_unsafe_extra(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        r = self.af("verify", "test", "L1", "--req", req, "--extra", "a;rm")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("非法字符", r.stdout)


if __name__ == "__main__":
    unittest.main()
