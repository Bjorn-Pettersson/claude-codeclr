#!/usr/bin/env python3
"""Runs /codeclr issue after issue, each in a fresh Claude Code session, so no session
carries the history of the issues before it. Run from inside the repo, in a terminal you can see.

By default each session is the normal interactive chat in this terminal: you watch it work and can
type into it. When the agent ends with a status line (DONE #N, GATE #N, ...) a Stop hook
(codeloop-stop-hook.py) writes it to a file, the loop closes the chat and starts the next.
--headless runs the old way (claude -p, output only in codeloop-logs/).

  codeloop.py --dry-run        show the next issue, its model and the command; run nothing
  codeloop.py --max 3          build up to 3 issues, then stop
  codeloop.py --issue 13       build only #13

Stops at a finished milestone, a review gate, a handoff, a blocker, a failed session, or when no issue is ready.
A Sonnet session that ends with ESCALATE is re-run once on Opus. Each session's list-price cost
(session-cost.py) goes to codeloop.csv next to this script.
The sessions run with --permission-mode dontAsk and only the tools in TOOLS, and the settings file denies force-pushes,
pushes to main, hard resets, rm -rf, sudo and writes to ~/.claude. Read it before you run the loop unattended."""
import argparse, atexit, csv, datetime, json, os, re, signal, subprocess, sys, time, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOGS = HERE / "codeloop-logs"
SETTINGS = HERE / "codeloop-settings.json"   # written on every start, with this machine's paths
DENY = ["Bash(git push --force*)", "Bash(git push -f*)", "Bash(git push origin main*)", "Bash(git push origin HEAD:main*)",
        "Bash(git reset --hard*)", "Bash(git clean*)", "Bash(git branch -D*)", "Bash(rm -rf*)", "Bash(sudo*)",
        "Bash(gh repo delete*)", "Bash(gh repo edit*)", "Bash(gh release*)",
        f"Write({Path.home()}/.claude/**)", f"Edit({Path.home()}/.claude/**)"]
TOOLS = "Bash,Read,Edit,Write,Glob,Grep,Agent,Skill,ToolSearch"
# While the loop runs, STATE/<repo>.json holds its pid.
# Creating STATE/<repo>.stop makes the loop stop after the current chat: no further issue starts.
STATE = Path.home() / ".claude/state/codeloop"
STATUS = re.compile(r"^(DONE|MILESTONE|GATE|ESCALATE|HANDOFF|BLOCKED) #(\d+)", re.M)

def sh(*args):
    return subprocess.run(args, capture_output=True, text=True, check=True).stdout

def issues():
    return json.loads(sh("gh", "issue", "list", "--state", "all", "--limit", "300",
                         "--json", "number,title,state,labels,milestone,body"))

def labels(i):
    return {l["name"] for l in i["labels"]}

def gate_waiting(all_issues):
    """A merged review gate without a verdict label stops the run."""
    for i in all_issues:
        if i["state"] == "CLOSED" and "review-gate" in labels(i) and not labels(i) & {"approved", "changes-requested"}:
            return i
    return None

def next_issue(all_issues, only=None):
    by_num = {i["number"]: i for i in all_issues}
    if only:
        return by_num.get(only)
    open_ = [i for i in all_issues if i["state"] == "OPEN" and i["milestone"]]
    if not open_:
        return None
    first = min(i["milestone"]["title"] for i in open_)
    ready = []
    for i in open_:
        if i["milestone"]["title"] != first:
            continue
        if "Needs human:" in (i["body"] or ""):
            continue
        blockers = [int(n) for n in re.findall(r"Blocked by #(\d+)", i["body"] or "")]
        if all(by_num.get(b, {}).get("state") == "CLOSED" for b in blockers):
            ready.append(i)
    return min(ready, key=lambda i: i["number"]) if ready else None

def model_of(i):
    return "sonnet" if "model:sonnet" in labels(i) else "opus"

def run_visible(issue, model, log, mode):
    """The real chat UI in this terminal. Returns when the Stop hook reports a status line,
    or when you quit the chat yourself (/exit or Ctrl+C twice)."""
    session = str(uuid.uuid4())
    status_file = log.with_suffix(".status")
    prompt = (f"/{mode} {issue}\n\nNobody may be watching. If you would stop to ask, end with BLOCKED "
              "and the question instead. Your last message must end with the status line.")
    cmd = ["claude", prompt, "--model", model, "--permission-mode", "dontAsk",
           "--allowedTools", TOOLS, "--settings", str(SETTINGS), "--session-id", session]
    env = dict(os.environ, CODELOOP_STATUS=str(status_file))
    p = subprocess.Popen(cmd, env=env)
    try:
        while p.poll() is None:
            if status_file.exists():
                time.sleep(3)  # let the last message render
                p.send_signal(signal.SIGINT); time.sleep(0.5); p.send_signal(signal.SIGINT)
                try:
                    p.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    p.terminate(); p.wait()
                break
            time.sleep(2)
    except KeyboardInterrupt:
        p.wait()
    subprocess.run(["stty", "sane"], stderr=subprocess.DEVNULL)
    print()
    result = status_file.read_text() if status_file.exists() else ""
    return session, result, 0 if result else (p.returncode or 1)

def run_session(issue, model, log, mode):
    prompt = (f"/{mode} {issue}\n\nYou run headless: nobody can answer questions. "
              "If you would stop to ask, end with BLOCKED and the question instead.")
    cmd = ["claude", "-p", prompt, "--model", model, "--permission-mode", "dontAsk",
           "--allowedTools", TOOLS, "--settings", str(SETTINGS), "--max-turns", "300",
           "--output-format", "stream-json", "--verbose"]
    session, result = None, ""
    with log.open("w") as out:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
        for line in p.stdout:
            out.write(line)
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            session = session or e.get("session_id")
            if e.get("type") == "result":
                result = e.get("result") or ""
        p.wait()
    return session, result, p.returncode

def cost_of(session):
    if not session:
        return ""
    try:
        m = re.search(r"TOTAL \$([\d.]+)", sh(sys.executable, str(HERE / "session-cost.py"), session))
        return m.group(1) if m else ""
    except subprocess.CalledProcessError:
        return ""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=1)
    ap.add_argument("--issue", type=int)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mode", default="codeclr", help="skill to run per issue")
    ap.add_argument("--headless", action="store_true", help="claude -p, nothing on screen")
    a = ap.parse_args()
    LOGS.mkdir(exist_ok=True)
    SETTINGS.write_text(json.dumps({
        "permissions": {"deny": DENY},
        "hooks": {"Stop": [{"hooks": [{"type": "command", "command": f"python3 {HERE / 'codeloop-stop-hook.py'}"}]}]},
    }, indent=2))
    repo = Path.cwd().name
    stop_file = STATE / f"{repo}.stop"
    if not a.dry_run:
        STATE.mkdir(parents=True, exist_ok=True)
        stop_file.unlink(missing_ok=True)
        state_file = STATE / f"{repo}.json"
        state_file.write_text(json.dumps({"pid": os.getpid(), "repo": str(Path.cwd()), "max": a.max,
                                          "started": int(time.time())}))
        def cleanup():
            try:
                if json.loads(state_file.read_text()).get("pid") == os.getpid():
                    state_file.unlink()
            except (OSError, ValueError):
                pass
            stop_file.unlink(missing_ok=True)
        atexit.register(cleanup)
    for _ in range(a.max):
        if stop_file.exists():
            print("Stop: the stop file exists.")
            return 0
        all_issues = issues()
        waiting = gate_waiting(all_issues)
        if waiting:
            print(f"Stop: review gate #{waiting['number']} waits for your verdict (label approved or changes-requested).")
            return 0
        i = next_issue(all_issues, a.issue)
        if not i or i["state"] != "OPEN":
            print("Stop: no open issue is ready.")
            return 0
        model = model_of(i)
        print(f"#{i['number']} {i['title']}  model: {model}")
        if a.dry_run:
            print("  would run: claude '/%s %d' --model %s --permission-mode dontAsk --settings %s" % (a.mode, i["number"], model, SETTINGS))
            return 0
        for attempt in ("first", "escalated"):
            stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")
            run = run_session if a.headless else run_visible
            session, result, code = run(i["number"], model, LOGS / f"{stamp}-{i['number']}-{model}.jsonl", a.mode)
            found = STATUS.findall(result)
            status = found[-1][0] if found else ("FAILED" if code else "NO-STATUS")
            cost = cost_of(session)
            with (HERE / "codeloop.csv").open("a", newline="") as f:
                csv.writer(f).writerow([stamp, Path.cwd().name, i["number"], model, status, cost, session, a.mode])
            print(f"  {status}  ${cost or '?'}  session {session}")
            if status == "ESCALATE" and model == "sonnet":
                model = "opus"
                continue
            break
        if status != "DONE":
            print(f"Stop: #{i['number']} ended with {status}. See the issue and {LOGS}.")
            return 0 if status in ("MILESTONE", "GATE", "HANDOFF") else 1
        if a.issue:
            return 0
    return 0

if __name__ == "__main__":
    sys.exit(main())
