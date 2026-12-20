#!/usr/bin/env python3
"""Portable engineering workflow and evidence helper; Python standard library only."""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time
import uuid

VERSION = "0.1.0"
EVENTS = ("SessionStart","UserPromptSubmit","PreToolUse","PostToolUse","PreCompact",
          "PostCompact","SubagentStart","SubagentStop","Stop","SessionEnd")
PHASES = ("discovery","prototype","waiting-product","design","implementation",
          "verification","waiting-user","blocked","complete")
ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent if ROOT.name == ".harness" else Path.cwd().resolve()
H = PROJECT / ".harness"
LOCAL = H / "local"
POLICY = H / "policy.json" if ROOT.name == ".harness" else ROOT / "policy.json"
MARK = "# BEGIN engineering-harness v0.1"
END = "# END engineering-harness v0.1"
GUIDE = """Read .harness/WORKFLOW.md when implementing or planning work; do not load it for unrelated questions.
Separate product scope from risk. For meaningful change, use the local harness task CLI and keep its phase current.
Use the existing project docs as source of truth. Ask about product behavior, not technical naming.
Before the first implementation or after relevant instruction changes, follow the compatibility review in .harness/WORKFLOW.md.
Product approval is not release approval. No production writes, deployment, secret access or protected CI edits.
Select necessary behavior tests by actual risk. No mandatory test count or blanket test matrix.
Run meaningful checks via `python .harness/harness.py run --kind <kind> -- <actual command>`.
Save important decisions immediately, maintain spec/ticket references, and report actual evidence and unverified items.
Never mark a blocked or unverified critical task complete. Read .harness/UPSTREAM.md only when relevant."""
def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()
def sha(b):
    return hashlib.sha256(b).hexdigest()
def load(path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))
def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name+"."+uuid.uuid4().hex+".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n",encoding="utf-8")
    os.replace(tmp,path)
def append(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    # one append write; no read-modify-write race for normal-sized event records
    line=(json.dumps(obj,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    fd=os.open(path,os.O_APPEND|os.O_CREAT|os.O_WRONLY,0o600)
    try: os.write(fd,line)
    finally: os.close(fd)
def rows(path):
    if not path.exists(): return []
    out=[]
    for line in path.read_text(encoding="utf-8").splitlines():
        try: out.append(json.loads(line))
        except json.JSONDecodeError: pass
    return out
def policy():
    return load(POLICY,{})
def state():
    return load(LOCAL/"state.json",{})
def event(event_name, **fields):
    append(LOCAL/"events.jsonl",{"at":now(),"event":event_name,**fields})
def safe_id(value):
    return sha(str(value).encode())[:16]
def scrub(s):
    # Best effort; raw prompts/output are not stored by default.
    s=re.sub(r"(?i)(password|passwd|secret|token|api[_-]?key|connectionstring)(\s*[:=]\s*)[^\s,;]+",r"\1\2[REDACTED]",str(s))
    s=re.sub(r"(?i)(?:postgres(?:ql)?|https?)://[^\s/@:]+:[^\s/@]+@", "[REDACTED-URL]@", s)
    s=re.sub(r"\b(?:sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9_]{12,})\b","[REDACTED]",s)
    return s
def git(*a):
    return subprocess.check_output(["git","-C",str(PROJECT),*a],stderr=subprocess.DEVNULL)
def fingerprint():
    # Git tracked + unignored untracked content; insensitive to commit metadata and
    # local telemetry. Never read ignored .env or secret files for fingerprinting.
    paths=set(git("ls-files","-z","--cached","--others","--exclude-standard").split(b"\0"))
    digest=hashlib.sha256()
    for raw in sorted(paths):
        if not raw: continue
        name=os.fsdecode(raw); p=PROJECT/name
        if name.startswith(".harness/local/"): continue
        digest.update(raw+b"\0")
        if p.is_symlink(): digest.update(os.fsencode(os.readlink(p)))
        elif p.is_file():
            with p.open("rb") as f:
                for block in iter(lambda:f.read(1024*1024),b""): digest.update(block)
        elif p.is_dir():
            # submodule commit pointer
            digest.update(subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],stderr=subprocess.DEVNULL))
        else: digest.update(b"<missing>")
        digest.update(b"\0")
    return digest.hexdigest()
def check_categories(s, fp=None):
    if not s.get("id"): return [],[]
    fp=fp or fingerprint()
    latest={}
    for row in rows(LOCAL/"evidence.jsonl"):
        if row.get("task_instance")==s.get("instance"):
            latest[row["kind"]]=row
    successful={k for k,v in latest.items() if v.get("exit_code")==0 and v.get("fingerprint")==fp and v.get("unchanged") is True}
    req=set(policy()["minimum_checks"].get(s["risk"],[]))|set(s.get("required",[]))
    # 'test' aggregate matched by any actual declared test category.
    if successful.intersection(policy()["test_kinds"]): successful.add("test")
    return sorted(req-successful),sorted(successful)
def instruction_fingerprint():
    # Small set of instruction/config files, not the product repository or raw logs.
    paths = set()
    for name in ("AGENTS.md", "CLAUDE.md", "CONTEXT.md", ".harness/WORKFLOW.md",
                 ".harness/policy.json", ".codex/config.toml", ".codex/hooks.json",
                 ".claude/settings.json"):
        paths.add(PROJECT / name)
    for folder in (".agents/skills", ".claude/skills", ".claude/rules"):
        base = PROJECT / folder
        if base.is_dir() and not base.is_symlink():
            paths.update(base.glob("**/*.md"))
    # Git-visible nested instruction files, without reading unrelated sources.
    for raw in git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split(b"\0"):
        if raw and Path(os.fsdecode(raw)).name in ("AGENTS.md", "CLAUDE.md", "CONTEXT.md"):
            paths.add(PROJECT / os.fsdecode(raw))
    digest = hashlib.sha256()
    sources = []
    for path in sorted(paths):
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(PROJECT):
            continue
        name = path.relative_to(PROJECT).as_posix()
        digest.update(name.encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
        sources.append(name)
    return digest.hexdigest(), sources

def compatibility_status():
    fp, sources = instruction_fingerprint()
    reviewed = load(LOCAL / "compatibility.json", {})
    return {"status": "current" if reviewed.get("fingerprint") == fp else "review_required",
            "fingerprint": fp, "sources": sources, "reviewed_at": reviewed.get("at")}

def compatibility_notice():
    if compatibility_status()["status"] == "review_required":
        return (" Existing-project compatibility review required before implementation. Read the "
                "compatibility section in .harness/WORKFLOW.md and review relevant conflicting instructions. "
                "Record the actual review using compatibility --record --note; do not infer consent.")
    return ""

def context():
    s=state()
    if not s: return "Engineering harness active. Read AGENTS.md and .harness/WORKFLOW.md as needed."
    return ("Engineering harness recovery: "+json.dumps({k:s.get(k) for k in
        ("id","title","scope","risk","phase","required","spec","ticket","next","product_approved")},
        ensure_ascii=False)[:2400]+
        ". Read referenced project docs and latest .harness/local/checkpoint.json; verify actual current evidence.")
def hook_output(runtime,event_name,message):
    if event_name in ("SessionStart","UserPromptSubmit","SubagentStart"):
        return {"hookSpecificOutput":{"hookEventName":event_name,"additionalContext":message}}
    # Pre/PostCompact plain stdout isn't injected in Codex. Shared systemMessage
    # is best-effort; SessionStart and UserPromptSubmit recover context again.
    return {"systemMessage":message}
def command_denial(payload):
    tool=str(payload.get("tool_name",""))
    data=payload.get("tool_input") or {}
    if not isinstance(data,dict): data={"value":str(data)}
    cmd=data.get("command") or ""
    if isinstance(cmd,list): cmd=" ".join(str(x) for x in cmd)
    cmd=str(cmd)
    for pat in policy()["blocked_patterns"]:
        if cmd and re.search(pat,cmd):
            return "Potential production/release/secret operation. Do not execute; ask user to perform approved operation separately."
    # Block direct edit tools/patches for protected files, not read-only lookups.
    if re.search(r"(?i)(edit|write|apply_patch|replace|delete|create_file|update_file)",tool):
        text=json.dumps(data,ensure_ascii=False).replace("\\","/").lower()
        for p in policy()["protected_paths"]:
            if p.lower() in text:
                return "Protected CI/harness configuration: user must handle change separately."
    # Shell write paths (heuristic, not full command parser)
    if cmd and re.search(r"(?i)(?:>>?|\b(?:rm|mv|cp|sed\s+-i|tee|chmod|del|Set-Content|Out-File)\b)",cmd):
        norm=cmd.replace("\\","/").lower()
        for p in policy()["protected_paths"]:
            if p.lower() in norm:
                return "Potential protected file modification. Do not execute."
    return None
def report_session(sid):
    es=[r for r in rows(LOCAL/"events.jsonl") if r.get("session")==sid]
    counts={}
    for r in es: counts[r["event"]]=counts.get(r["event"],0)+1
    started=next((r["at"] for r in es if r["event"]=="SessionStart"),None)
    duration=None
    if started: duration=(dt.datetime.fromisoformat(now())-dt.datetime.fromisoformat(started)).total_seconds()
    checks=[r for r in rows(LOCAL/"evidence.jsonl") if started and r.get("at","")>=started]
    decisions=[r for r in rows(LOCAL/"decisions.jsonl") if started and r.get("at","")>=started]
    result={"checks":len(checks),"failed_checks":sum(r.get("exit_code")!=0 for r in checks),
            "product_approvals":sum(r.get("kind")=="product" for r in decisions),
            "task_title":state().get("title"),"session":sid,"started":started,"ended":now(),"seconds":duration,
            "events":counts,"task":state().get("id"),"phase":state().get("phase"),
            "manual_review_minutes":None,"escaped_defects":None,"token_usage":None,
            "note":"Unknown metrics remain null; add retrospective observations manually."}
    save(LOCAL/"sessions"/(sid+".json"),result)
def handle_hook(runtime,payload):
    name=payload.get("hook_event_name","")
    sid=safe_id(payload.get("session_id","unknown"))
    tid=safe_id(payload.get("turn_id",payload.get("session_id","unknown")))
    row={"session":sid,"turn":tid}
    if name=="UserPromptSubmit":
        prompt=str(payload.get("prompt","")); row.update(prompt_hash=sha(prompt.encode()),prompt_chars=len(prompt))
        if policy().get("capture_prompt_text"): row["prompt_redacted"]=scrub(prompt)[:4000]
        # Do not reset retry counter on synthetic continuation prompts. Key the
        # budget to task instance, reset only on a new task or fresh evidence.
    if name in ("PreToolUse","PostToolUse"):
        row["tool"]=str(payload.get("tool_name",""))[:120]
    if name in ("SubagentStart","SubagentStop"):
        row["agent"]=safe_id(payload.get("agent_id","")); row["agent_type"]=str(payload.get("agent_type",""))[:100]
    event(name or "Unknown",**row)
    if name=="PreToolUse":
        reason=command_denial(payload)
        if reason:
            event("GuardDenied",**row)
            return {"hookSpecificOutput":{"hookEventName":name,"permissionDecision":"deny","permissionDecisionReason":reason}}
    if name in ("SessionStart","UserPromptSubmit","SubagentStart"):
        message = context()
        if name == "SessionStart":
            message += compatibility_notice()
        elif name == "UserPromptSubmit" and not (LOCAL / "compatibility.json").exists():
            message += " First-time compatibility review pending; see .harness/WORKFLOW.md before implementation."
        return hook_output(runtime,name,message)
    if name=="PreCompact":
        save(LOCAL/"checkpoint.json",{"at":now(),"state":state(),"decisions":rows(LOCAL/"decisions.jsonl")[-10:],
             "note":"Mechanical snapshot only; agent must persist semantic decisions immediately."})
        return {"systemMessage":"Saved checkpoint. Persist any unrecorded consequential decisions to project docs."}
    if name=="PostCompact":
        save(LOCAL/"recovery.json",{"at":now(),"context":context()})
        return hook_output(runtime,name,context())
    if name=="Stop":
        s=state()
        if s.get("phase") in ("implementation","verification"):
            missing,_=check_categories(s)
            # Even if minimum checks pass, the agent must explicitly finish or
            # mark waiting/blocked. Avoid stopping discovery/genuine questions.
            if missing:
                budget=load(LOCAL/"stop-budget.json",{})
                key=s["instance"]
                used=budget.get(key,0)
                if used<policy()["stop_max_retries"]:
                    budget[key]=used+1; save(LOCAL/"stop-budget.json",budget)
                    event("VerificationContinue",**row,missing=missing)
                    return {"decision":"block","reason":"Missing fresh evidence: "+", ".join(missing)+
                      ". Continue: run relevant tests via harness run, diagnose/fix failures, verify. If genuinely blocked or waiting on user, set task phase accordingly and report. Do not fake evidence."}
                event("VerificationUnresolved",**row,missing=missing)
                return {"systemMessage":"Verification incomplete: "+", ".join(missing)+". Report incomplete, do not mark complete."}
    if name=="SessionEnd":
        report_session(sid)
    return {}
def install(project,runtime):
    project=Path(project).resolve()
    if not (project/".git").exists(): raise ValueError("Select a Git project root; git init first.")
    dest=project/".harness"; copies={"harness.py":ROOT/"harness.py","WORKFLOW.md":ROOT/"WORKFLOW.md",
        "policy.json":ROOT/"policy.json","UPSTREAM.md":ROOT/"UPSTREAM.md"}
    for name,source in copies.items():
        target=dest/name
        if target.exists() and target.read_bytes()!=source.read_bytes():
            raise ValueError(f"Existing {target} differs; review manually. No overwrite.")
    runtimes=["codex","claude"] if runtime=="both" else [runtime]
    changes={}
    for rt in runtimes:
        path=project/(".codex/hooks.json" if rt=="codex" else ".claude/settings.json")
        data=load(path,{})
        hooks=data.setdefault("hooks",{})
        cmdargs=[sys.executable,str(dest/"harness.py"),"hook","--runtime",rt]
        cmd=subprocess.list2cmdline(cmdargs) if os.name=="nt" else shlex.join(cmdargs)
        for ev in EVENTS:
            handler={"type":"command","command":cmd}
            if ev=="SessionEnd" and rt=="codex": handler["timeout"]=3
            for group in hooks.get(ev,[]):
                for old in group.get("hooks",[]):
                    oldcmd=old.get("command","")
                    if "harness.py" in oldcmd and ("hook --runtime "+rt) in oldcmd:
                        old["command"]=cmd
            if not any(x.get("command")==cmd for g in hooks.get(ev,[]) for x in g.get("hooks",[])):
                hooks.setdefault(ev,[]).append({"hooks":[handler]})
        changes[path]=data
    # Preflight succeeded; now write. Reinstall is idempotent.
    dest.mkdir(exist_ok=True)
    for name,source in copies.items():
        target=dest/name
        if not target.exists(): shutil.copy2(source,target)
    if (ROOT/"templates").exists():
        (dest/"templates").mkdir(exist_ok=True)
        for src in (ROOT/"templates").iterdir():
            if not (dest/"templates"/src.name).exists(): shutil.copy2(src,dest/"templates"/src.name)
    for rt in runtimes:
        skill_dir=project/(".agents/skills" if rt=="codex" else ".claude/skills")
        for src in (ROOT/"skills").glob("*/SKILL.md"):
            target=skill_dir/src.parent.name/"SKILL.md"
            if target.exists() and target.read_bytes()!=src.read_bytes():
                print("Keeping existing skill:",target)
                continue
            if not target.exists():
                target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,target)
    for path,data in changes.items(): save(path,data)
    files=["AGENTS.md"]+ (["CLAUDE.md"] if "claude" in runtimes else [])
    for name in files:
        path=project/name
        old=path.read_text(encoding="utf-8") if path.exists() else ""
        if MARK not in old:
            path.write_text(old.rstrip()+"\n\n"+MARK+"\n"+GUIDE+"\n"+END+"\n",encoding="utf-8")
    gi=project/".gitignore"; old=gi.read_text(encoding="utf-8") if gi.exists() else ""
    if ".harness/local/" not in old.splitlines():
        gi.write_text(old.rstrip()+"\n.harness/local/\n",encoding="utf-8")
    # Runtime hooks use machine-specific paths; local settings are generated for
    # this checkout. Review changes before committing; re-install per machine.
    print("Installed harness in",project,"for",runtime)
    print("Review hook changes and trust them in your runtime. Local evidence stays ignored.")
def do_task(a):
    s=state()
    if a.action=="start":
        if s and s.get("phase") not in ("complete","blocked") and not a.replace:
            raise ValueError("Existing active task; use phase/complete or expressly --replace.")
        if a.scope not in ("S0","S1","S2","S3","S4") or a.risk not in ("R0","R1","R2","R3","R4"):
            raise ValueError("Choose valid scope and risk.")
        if a.phase not in PHASES or a.phase=="complete": raise ValueError("Invalid phase")
        if a.scope=="S4" and a.phase in ("implementation","verification"):
            raise ValueError("New product requires recorded product approval before implementation.")
        s={"id":a.id,"instance":uuid.uuid4().hex,"title":scrub(a.title),"scope":a.scope,
           "risk":a.risk,"reason":a.reason,"phase":a.phase,"required":a.require or [],
           "spec":a.spec,"ticket":a.ticket,"started":now(),"product_approved":False,
           "approval_required":a.scope=="S4" or a.approval_required,"next":""}
        if s["approval_required"] and a.phase in ("implementation","verification"):
            raise ValueError("Record product approval before implementation.")
    elif not s: raise ValueError("No active task")
    elif a.action=="phase":
        if a.phase=="complete": raise ValueError("Use task complete.")
        if a.phase in ("implementation","verification") and s.get("approval_required") and not s.get("product_approved"):
            raise ValueError("Explicit product approval is required")
        s["phase"]=a.phase
        if a.next is not None: s["next"]=scrub(a.next)
    elif a.action=="risk":
        if int(a.risk[1:])<int(s["risk"][1:]) and not a.reason:
            raise ValueError("Lower risk requires reason")
        s["risk"]=a.risk; s["reason"]=scrub(a.reason)
    elif a.action=="complete":
        if s["phase"] not in ("implementation","verification"): raise ValueError("Not in implementation/verification")
        missing,_=check_categories(s)
        if missing: raise ValueError("Missing fresh checks: "+", ".join(missing))
        s["phase"]="complete"; s["completed"]=now()
    save(LOCAL/"state.json",s); event("Task"+a.action.capitalize(),task=s["id"],scope=s["scope"],risk=s["risk"],phase=s["phase"])
    print(json.dumps(s,ensure_ascii=False,indent=2))
def do_run(a):
    s=state()
    if not s or s.get("phase") not in ("implementation","verification"):
        raise ValueError("Start implementation/verification task before recording evidence.")
    cmd=a.command
    if cmd and cmd[0]=="--": cmd=cmd[1:]
    if not cmd: raise ValueError("No command")
    reason=command_denial({"tool_name":"Bash","tool_input":{"command":shlex.join(cmd)}})
    if reason: raise ValueError(reason)
    before=fingerprint(); started=time.monotonic()
    # Execute argv without shell expansion. Child output shown, not persisted by
    # default; store digest and exit code (not raw customer data or secrets).
    proc=subprocess.Popen(cmd,cwd=PROJECT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    digest=hashlib.sha256()
    assert proc.stdout
    for block in iter(lambda:proc.stdout.read1(65536),b""):
        digest.update(block); sys.stdout.buffer.write(block);sys.stdout.buffer.flush()
    rc=proc.wait(); after=fingerprint()
    row={"at":now(),"task":s["id"],"task_instance":s["instance"],"kind":a.kind,
         "command":scrub(shlex.join(cmd)),"exit_code":rc,"seconds":round(time.monotonic()-started,3),
         "fingerprint":before,"unchanged":before==after,"output_sha256":digest.hexdigest()}
    append(LOCAL/"evidence.jsonl",row); event("CheckRun",task=s["id"],kind=a.kind,exit_code=rc)
    print("\nEvidence:",json.dumps(row,ensure_ascii=False))
    return rc or (1 if before!=after else 0)
def main():
    p=argparse.ArgumentParser(description=f"Engineering harness {VERSION}")
    sub=p.add_subparsers(dest="cmd",required=True)
    i=sub.add_parser("install");i.add_argument("--project",required=True);i.add_argument("--runtime",choices=["codex","claude","both"],default="codex")
    h=sub.add_parser("hook");h.add_argument("--runtime",choices=["codex","claude"],required=True)
    t=sub.add_parser("task"); ts=t.add_subparsers(dest="action",required=True)
    st=ts.add_parser("start");st.add_argument("--id",required=True);st.add_argument("--title",required=True);st.add_argument("--scope",required=True);st.add_argument("--risk",required=True);st.add_argument("--reason",default="");st.add_argument("--phase",choices=PHASES,default="discovery");st.add_argument("--require",action="append");st.add_argument("--spec",default="");st.add_argument("--ticket",default="");st.add_argument("--approval-required",action="store_true");st.add_argument("--replace",action="store_true")
    ph=ts.add_parser("phase");ph.add_argument("--phase",choices=PHASES,required=True);ph.add_argument("--next")
    ri=ts.add_parser("risk");ri.add_argument("--risk",choices=["R0","R1","R2","R3","R4"],required=True);ri.add_argument("--reason",required=True)
    ts.add_parser("complete")
    ch=sub.add_parser("checkpoint");ch.add_argument("--kind",choices=["product","decision","release","retro"],required=True);ch.add_argument("--note",required=True)
    r=sub.add_parser("run");r.add_argument("--kind",required=True);r.add_argument("command",nargs=argparse.REMAINDER)
    sub.add_parser("status");sub.add_parser("verify");sub.add_parser("release-check");sub.add_parser("stats")
    co=sub.add_parser("compatibility");co.add_argument("--record",action="store_true");co.add_argument("--note",default="")
    a=p.parse_args()
    if a.cmd=="install": install(a.project,a.runtime);return 0
    if a.cmd=="hook":
        try:
            payload=json.load(sys.stdin);result=handle_hook(a.runtime,payload)
            if a.runtime=="claude" and payload.get("hook_event_name")=="PreCompact":
                print("Preserve confirmed important product/architecture decisions, active ticket, unresolved questions, and next action in summary. "+context())
            else: print(json.dumps(result,ensure_ascii=False))
            return 0
        except Exception as e:
            # Surface hook errors, never silently pass as verification.
            print("Harness hook error: "+str(e),file=sys.stderr);return 1
    if a.cmd=="task": do_task(a);return 0
    if a.cmd=="checkpoint":
        s=state()
        if not s: raise ValueError("No active task")
        append(LOCAL/"decisions.jsonl",{"at":now(),"task":s["id"],"kind":a.kind,"note":scrub(a.note)})
        if a.kind=="product": s["product_approved"]=True;save(LOCAL/"state.json",s)
        # release note not sufficient authorization to execute deployment.
        print("Checkpoint recorded. Actual user approval must exist in conversation.");return 0
    if a.cmd=="run": return do_run(a)
    if a.cmd=="compatibility":
        result=compatibility_status()
        if a.record:
            if not a.note.strip(): raise ValueError("Record actual reviewed rules and any unresolved conflicts.")
            save(LOCAL/"compatibility.json",{"at":now(),"fingerprint":result["fingerprint"],
                 "sources":result["sources"],"note":scrub(a.note)})
            event("CompatibilityReviewed")
            result=compatibility_status()
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    if a.cmd=="status": print(json.dumps(state(),ensure_ascii=False,indent=2));return 0
    if a.cmd=="stats":
        print(json.dumps([load(x) for x in sorted((LOCAL/"sessions").glob("*.json"))],indent=2));return 0
    if a.cmd in ("verify","release-check"):
        s=state()
        if not s: raise ValueError("No active task")
        missing,passed=check_categories(s)
        result={"task":s["id"],"phase":s["phase"],"fresh_passed":passed,"missing":missing}
        if a.cmd=="release-check":
            result["deployment_authorized"]=False
            result["note"]="Review all product tasks and external CI, staging, recovery, explicit human release approval independently; this CLI never authorizes deployment."
        print(json.dumps(result,indent=2));return int(bool(missing) or (a.cmd=="release-check" and s["phase"]!="complete"))
    return 1
if __name__=="__main__":
    try: sys.exit(main())
    except (ValueError,OSError,subprocess.SubprocessError,json.JSONDecodeError) as exc:
        print("Harness:",exc,file=sys.stderr);sys.exit(1)
