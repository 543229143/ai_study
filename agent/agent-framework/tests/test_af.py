import os
import json
import shutil
import time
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
        (self.fw / "profiles").mkdir()
        (self.fw / "profiles" / "test-profile.md").write_text("# PROFILE_SENTINEL\n", encoding="utf-8")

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
profile: test-profile
required_layers: [L1]
isolate_extra: true
commands:
  L1: python3 -c "print('ok')"
  L2: python3 -c "import time; time.sleep(2)"
  L4: >-
    python3 -c "print('Tests run: 0, Failures: 0, Errors: 0, Skipped: 0')"
forbidden_paths:
  - secret/**
sensitive_paths: []
commit:
  mode: manual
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

## 验收标准（AC）

- **AC1** 改动可验证

## 任务

- [ ] **T01** 做一个可验证改动（满足：AC1）
  - 判定证据：`af verify test L1 --req {req}` → 通过
  - 只改：`src.txt`
  - 依据：单测

## 已知缺口

- [ ] G01 暂无

## 假设与未决问题

- 假设：无
- 未决：无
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

    def test_verify_zero_tests_is_failure(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        r = self.af("verify", "test", "L4", "--req", req)
        self.assertEqual(r.returncode, 1, r.stdout)
        md = sorted((self._req_dir(req) / "checkpoints").glob("T01-L4-*.md"))[-1]
        text = md.read_text(encoding="utf-8")
        self.assertIn("结论: 未通过", text)
        self.assertIn("检测到 0 个测试执行", text)

    def test_verify_isolates_multiple_extra_tests(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        r = self.af("verify", "test", "L1", "--req", req, "--extra", "ATest,BTest")
        self.assertEqual(r.returncode, 0, r.stdout)
        md = sorted((self._req_dir(req) / "checkpoints").glob("T01-L1-*.md"))[-1]
        text = md.read_text(encoding="utf-8")
        self.assertIn("- 批次: 2", text)
        self.assertIn("### [1/2]", (self._req_dir(req) / "checkpoints" / md.name.replace(".md", ".log")).read_text(encoding="utf-8"))

    def test_record_imports_external_test_evidence(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        self._write_checkpoint(req)
        log = self.tmp / "autotest.log"
        log.write_text("Tests run: 3, Failures: 0, Errors: 0, Skipped: 0\n", encoding="utf-8")
        r = self.af("record", "test", "L2", "--req", req, "--cmd", "mvn test -Dtest=XxxTest",
                    "--log", str(log), "--exit-code", "0", "--source", "backend-service-autotest")
        self.assertEqual(r.returncode, 0, r.stdout)
        md = sorted((self._req_dir(req) / "checkpoints").glob("T01-L2-*.md"))[-1]
        text = md.read_text(encoding="utf-8")
        self.assertIn("来源流程: backend-service-autotest", text)
        self.assertIn("结论: 通过", text)
        # zero-test log imported must fail
        zero_log = self.tmp / "zero.log"
        zero_log.write_text("No tests found\n", encoding="utf-8")
        r = self.af("record", "test", "L2", "--req", req, "--cmd", "mvn test",
                    "--log", str(zero_log), "--exit-code", "0", "--source", "backend-service-autotest")
        self.assertEqual(r.returncode, 1, r.stdout)
        md = sorted((self._req_dir(req) / "checkpoints").glob("T01-L2-*.md"))[-1]
        self.assertIn("检测到 0 个测试执行", md.read_text(encoding="utf-8"))

    def test_prompt_loads_profile(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        r = self.af("prompt", "test", "--req", req)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("PROFILE_SENTINEL", r.stdout)

    def test_signoff_per_task_commit(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        yml = self.fw / "projects" / "test.yml"
        yml.write_text(yml.read_text(encoding="utf-8").replace("mode: manual", "mode: per_task"), encoding="utf-8")
        self._write_plan(req)
        self._write_checkpoint(req, conclusion="通过")
        (self.proj / "src.txt").write_text("v2\n", encoding="utf-8")
        self.af("verify", "test", "L1", "--req", req)
        r = self.af("signoff", "test", "--req", req)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("commit.mode=per_task", r.stdout)
        msg = subprocess.check_output(["git", "-C", str(self.proj), "log", "-1", "--format=%s"], text=True).strip()
        self.assertIn(req, msg)
        status = subprocess.check_output(["git", "-C", str(self.proj), "status", "--porcelain"], text=True).strip()
        self.assertEqual(status, "")

    def test_clean_removes_only_old_auto_evidence(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        ck = self._req_dir(req) / "checkpoints"
        old_md = ck / "T01-L1-20200101-000000.md"
        old_log = ck / "T01-L1-20200101-000000.log"
        old_md.write_text("old", encoding="utf-8")
        old_log.write_text("old", encoding="utf-8")
        manual = ck / "T01.md"
        manual.write_text("manual", encoding="utf-8")
        old_ts = time.time() - 40 * 86400
        for f in [old_md, old_log, manual]:
            os.utime(f, (old_ts, old_ts))
        r = self.af("clean", "test", "--days", "30", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("would remove", r.stdout)
        self.assertTrue(old_md.exists())
        r = self.af("clean", "test", "--days", "30")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertFalse(old_md.exists())
        self.assertFalse(old_log.exists())
        self.assertTrue(manual.exists())

    def test_state_lock_blocks_concurrent_writer(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        rdir = self._req_dir(req)
        (rdir / ".lock").write_text(json.dumps(
            {"pid": os.getpid(), "token": "x", "time": "2026-12-18T00:00:00", "command": "verify"}
        ), encoding="utf-8")
        r = self.af("verify", "test", "L1", "--req", req, "--extra", "XTest")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("需求目录被占用", r.stdout)
        (rdir / ".lock").unlink()
        r = self.af("verify", "test", "L1", "--req", req, "--extra", "XTest")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_doctor_checks_profile_skills_plan(self):
        req = "REQ-20260909-01"
        # 初始：profile 存在、无 skills（WARN）、状态目录空（WARN）=> OK
        (self.fw / "state" / "test").mkdir(parents=True, exist_ok=True)
        r = self.af("doctor", "test")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("尚无需求目录", r.stdout)
        # 缺 profile 文件 -> FAIL
        (self.fw / "profiles" / "test-profile.md").unlink()
        r = self.af("doctor", "test")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("profile 文件不存在", r.stdout)
        # skills.test 为空 -> FAIL
        yml = self.fw / "projects" / "test.yml"
        txt = yml.read_text(encoding="utf-8")
        yml.write_text(txt.replace("profile: test-profile", "profile: test-profile\nskills:\n  test: \"\"")
                       .replace("profile: test-profile", "profile: test-profile"), encoding="utf-8")
        # 上面写入时 profile 行被替换了两处? 实际只命中一次；恢复一个有效 profile 文件
        (self.fw / "profiles" / "test-profile.md").write_text("# P\n", encoding="utf-8")
        r = self.af("doctor", "test")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("skills.test 未声明或为空", r.stdout)
        # 去掉坏 skills，建需求目录后删 plan.md -> FAIL
        yml.write_text(txt, encoding="utf-8")
        self.af("new", req, "test")
        (self._req_dir(req) / "plan.md").unlink()
        r = self.af("doctor", "test")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("缺少 plan.md", r.stdout)

    def test_lint_requires_ac_mapping(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        plan = self._req_dir(req) / "plan.md"
        txt = plan.read_text(encoding="utf-8")
        plan.write_text(txt.replace("（满足：AC1）", ""), encoding="utf-8")
        r = self.af("lint", "test", "--req", req)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("未关联任何 AC", r.stdout)
        plan.write_text(txt.replace("- **AC1** 改动可验证\n", ""), encoding="utf-8")
        r = self.af("lint", "test", "--req", req)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("缺少「## 验收标准（AC）」", r.stdout)

    def test_gate_blocks_open_issues(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        self._write_checkpoint(req, conclusion="通过")
        plan = self._req_dir(req) / "plan.md"
        txt = plan.read_text(encoding="utf-8")
        plan.write_text(txt.replace("- 未决：无", "- 未决：\n  - [ ] 反馈时间时区未确认"), encoding="utf-8")
        self.af("verify", "test", "L1", "--req", req)
        r = self.af("gate", "test", "--req", req)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("存在未决问题", r.stdout)

    def test_converge_reports_ac_gaps_and_converged(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        self._write_checkpoint(req, conclusion="通过")
        # unchecked / no evidence -> gap
        r = self.af("converge", "test", "--req", req)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("AC1: GAP", r.stdout)
        # sign off via allow-partial? use conclusion 通过 already -> no partial
        self.af("verify", "test", "L1", "--req", req)
        # G01 placeholder known gap still unchecked -> converge gap
        r = self.af("converge", "test", "--req", req)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("已知缺口未关闭", r.stdout)
        # close known gap and task
        plan = self._req_dir(req) / "plan.md"
        txt = plan.read_text(encoding="utf-8").replace("- [ ] G01 暂无", "- [x] G01 暂无")
        plan.write_text(txt, encoding="utf-8")
        r = self.af("signoff", "test", "--req", req)
        self.assertEqual(r.returncode, 0, r.stdout)
        r = self.af("converge", "test", "--req", req)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("AC1: COVERED", r.stdout)
        self.assertIn("Converged", r.stdout)

    def test_verify_rejects_unsafe_extra(self):
        req = "REQ-20260909-01"
        self.af("new", req, "test")
        self._write_plan(req)
        r = self.af("verify", "test", "L1", "--req", req, "--extra", "a;rm")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("非法字符", r.stdout)


if __name__ == "__main__":
    unittest.main()
