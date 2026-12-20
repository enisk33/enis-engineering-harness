import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SOURCE=Path(__file__).resolve().parents[1]
class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.repo=Path(self.tmp.name)
        subprocess.run(["git","init","-q",str(self.repo)],check=True)
        (self.repo/"AGENTS.md").write_text("Existing guidance\n")
        (self.repo/"app.txt").write_text("original\n")
        (self.repo/".claude").mkdir()
        (self.repo/".claude/settings.json").write_text(json.dumps({"permissions":{"allow":["Read"]},"hooks":{"Stop":[{"hooks":[{"type":"command","command":"echo original"}]}]}}))
        self.run_source("install","--project",str(self.repo),"--runtime","both")
        self.local=self.repo/".harness/local"
        self.exe=self.repo/".harness/harness.py"
    def tearDown(self):
        self.tmp.cleanup()
    def run_source(self,*args):
        return subprocess.run([sys.executable,str(SOURCE/"harness.py"),*args],cwd=self.repo,capture_output=True,text=True,check=True)
    def cli(self,*args,ok=True):
        r=subprocess.run([sys.executable,str(self.exe),*args],cwd=self.repo,capture_output=True,text=True)
        if ok: self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        else: self.assertNotEqual(r.returncode,0,r.stdout+r.stderr)
        return r
    def hook(self,event,runtime="codex",**values):
        p={"hook_event_name":event,"session_id":"S1","turn_id":"T1",**values}
        r=subprocess.run([sys.executable,str(self.exe),"hook","--runtime",runtime],cwd=self.repo,input=json.dumps(p),capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        if runtime=="claude" and event=="PreCompact": return r.stdout
        return json.loads(r.stdout)
    def task(self,scope="S2",risk="R3",phase="implementation",*args):
        self.cli("task","start","--id","T1","--title","test task","--scope",scope,"--risk",risk,"--phase",phase,*args)
    def test_install_preserves_existing_and_is_idempotent(self):
        self.run_source("install","--project",str(self.repo),"--runtime","both")
        self.assertEqual((self.repo/"AGENTS.md").read_text().count("BEGIN engineering-harness"),1)
        config=json.loads((self.repo/".claude/settings.json").read_text())
        self.assertEqual(config["permissions"]["allow"],["Read"])
        self.assertEqual(len(config["hooks"]["Stop"]),2)
        self.assertTrue((self.repo/".agents/skills/grill-with-docs/SKILL.md").exists())
        self.assertTrue((self.repo/".claude/skills/to-tickets/SKILL.md").exists())
    def test_different_policy_not_overwritten(self):
        p=self.repo/".harness/policy.json";p.write_text("{}")
        r=subprocess.run([sys.executable,str(SOURCE/"harness.py"),"install","--project",str(self.repo)],capture_output=True)
        self.assertNotEqual(r.returncode,0);self.assertEqual(p.read_text(),"{}")
    def test_stop_continue_bounded_and_completion_rejected(self):
        self.task()
        for _ in range(2): self.assertEqual(self.hook("Stop")["decision"],"block")
        self.assertIn("incomplete",self.hook("Stop")["systemMessage"])
        self.cli("task","complete",ok=False)
    def test_evidence_invalidated_by_source_edit(self):
        self.task()
        self.cli("run","--kind","integration","--",sys.executable,"-c","print('actual command executed')")
        self.cli("verify")
        (self.repo/"app.txt").write_text("changed")
        self.cli("verify",ok=False)
        self.cli("task","complete",ok=False)
        self.cli("run","--kind","integration","--",sys.executable,"-c","print('checked new source')")
        self.cli("task","complete")
    def test_failed_latest_check_overrides_success(self):
        self.task()
        self.cli("run","--kind","test","--",sys.executable,"-c","pass")
        self.cli("run","--kind","test","--",sys.executable,"-c","raise SystemExit(1)",ok=False)
        self.cli("verify",ok=False)
    def test_s4_product_approval_required(self):
        self.task("S4","R3","discovery")
        self.cli("task","phase","--phase","implementation",ok=False)
        self.cli("checkpoint","--kind","product","--note","explicit simulated approval")
        self.cli("task","phase","--phase","implementation")
    def test_discovery_and_blocked_not_forced(self):
        self.task("S3","R3","discovery")
        self.assertEqual(self.hook("Stop"),{})
        self.cli("task","phase","--phase","blocked")
        self.assertEqual(self.hook("Stop"),{})
    def test_guard_blocks_deploy_production_protected_file(self):
        for command in ["railway up","dotnet ef database update --environment Production","git push origin main","cat .env.production"]:
            got=self.hook("PreToolUse",tool_name="Bash",tool_input={"command":command})
            self.assertEqual(got["hookSpecificOutput"]["permissionDecision"],"deny",command)
        self.assertEqual(self.hook("PreToolUse",tool_name="Bash",tool_input={"command":"dotnet test"}),{})
        self.assertEqual(self.hook("PreToolUse",tool_name="apply_patch",tool_input={"command":"*** Update File: .github/workflows/build.yml"})["hookSpecificOutput"]["permissionDecision"],"deny")
    def test_lifecycle_privacy_and_recovery(self):
        self.task("S3","R2","discovery")
        self.hook("SessionStart")
        self.hook("UserPromptSubmit",prompt="secret=NEVER_STORE_THIS")
        self.hook("SubagentStart",agent_id="worker")
        self.hook("SubagentStop",agent_id="worker")
        self.hook("PreCompact")
        self.hook("PostCompact")
        self.hook("PostToolUse",tool_name="Bash",tool_input={"command":"secret=DO_NOT_STORE"})
        self.hook("SessionEnd")
        self.assertTrue((self.local/"checkpoint.json").exists())
        self.assertTrue((self.local/"recovery.json").exists())
        logs=(self.local/"events.jsonl").read_text()
        self.assertNotIn("NEVER_STORE_THIS",logs);self.assertNotIn("DO_NOT_STORE",logs)
        report=json.loads(next((self.local/"sessions").glob("*.json")).read_text())
        self.assertEqual(report["events"]["SubagentStart"],1)
        self.assertIsNone(report["token_usage"])
    def test_compatibility_review_records_and_detects_instruction_changes(self):
        msg=self.hook("SessionStart")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("compatibility review required",msg)
        status=json.loads(self.cli("compatibility").stdout)
        self.assertEqual(status["status"],"review_required")
        original=(self.repo/"AGENTS.md").read_text()
        self.cli("compatibility","--record",ok=False)
        self.cli("compatibility","--record","--note","Reviewed project guidance; preserve existing stack.")
        self.assertEqual(json.loads(self.cli("compatibility").stdout)["status"],"current")
        msg=self.hook("SessionStart")["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn("compatibility review required",msg)
        (self.repo/"app.txt").write_text("ordinary product code change")
        self.assertEqual(json.loads(self.cli("compatibility").stdout)["status"],"current")
        (self.repo/"AGENTS.md").write_text(original+"\nNew project rule.\n")
        self.assertEqual(json.loads(self.cli("compatibility").stdout)["status"],"review_required")
        msg=self.hook("SessionStart")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("compatibility review required",msg)
    def test_trivial_task_no_mandatory_test(self):
        self.task("S0","R0")
        self.cli("task","complete")
        r=self.cli("release-check")
        self.assertFalse(json.loads(r.stdout)["deployment_authorized"])
    def test_required_check_kind(self):
        self.task("S2","R3","implementation","--require","concurrency")
        self.cli("run","--kind","integration","--",sys.executable,"-c","pass")
        self.cli("verify",ok=False)
        self.cli("run","--kind","concurrency","--",sys.executable,"-c","pass")
        self.cli("verify")
if __name__=="__main__":
    unittest.main()
