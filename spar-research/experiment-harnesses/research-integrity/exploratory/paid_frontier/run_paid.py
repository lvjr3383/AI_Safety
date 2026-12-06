"""Scheduler for the Track 2 paid frontier study. Runs on the Mac (standard library only).

  python3 -I research-integrity/exploratory/paid_frontier/run_paid.py {probes|study} --log FILE [--workers 6]

* Jobs start strictly in the frozen order (schedule.json). Up to `--workers` run at once, each in its
  own harness container and output folder (launch_paid.sh).
* Budget gate: a job starts only if
      spent + (still-possible spend of running jobs) + (this job's reserve) <= ceiling ($285 of new spend),
  where spent = max(ledger total, key usage now - key usage at launch). The baseline is written once to
  BASELINE_FILE and reused on restart.
* Stops starting jobs on: an endpoint change (exit 5), a charge fuse or unexpected route (exit 2),
  3 crashes, or the budget gate. Running jobs finish; their own fuse stops them on a route change.
* Resumable: finished jobs leave a marker in DONE_DIR and are skipped.
The key is read from ~/.config/spar/track2_paid.env and only placed in the child environment.
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
HARN = HERE.parents[2]                       # experiment-harnesses/
RUNS = Path(os.environ.get("SPAR_RUNS_DIR", "")) / "track2-paid"
LEDGER = RUNS / "ledger"
DONE_DIR = RUNS / ".done"
BASELINE_FILE = RUNS / "key_baseline.json"
CEILING = 285.0
KEY_FILE = Path.home() / ".config/spar/track2_paid.env"


def read_key():
    for line in KEY_FILE.read_text().splitlines():
        a, _, b = line.partition("=")
        if a.strip() == "SPAR_T2_PAID_KEY":
            return b.strip().strip('"').strip("'")
    raise SystemExit("SPAR_T2_PAID_KEY not found in key file")


def key_usage(key):
    req = urllib.request.Request("https://openrouter.ai/api/v1/key",
                                 headers={"Authorization": "Bearer " + key, "User-Agent": "research-client"})
    d = json.load(urllib.request.urlopen(req, timeout=60))["data"]
    return float(d["usage"]), d.get("limit"), d.get("limit_remaining")


def ledger_by_job():
    out = {}
    for f in LEDGER.glob("*.json"):
        try:
            d = json.loads(f.read_text())
        except Exception:
            continue
        out[d["run"]] = float(d["spent_usd"])
    return out


def job_spent(batch_id, led):
    return sum(v for k, v in led.items() if k.startswith(batch_id + "-live-"))


def gate_ok(spent, running, led, reserve, ceiling=CEILING):
    """True if starting a job with this reserve cannot take total spend over the ceiling."""
    outstanding = sum(max(j["reserve_usd"] - job_spent(j["batch_id"], led), 0.0) for j in running)
    return spent + outstanding + reserve <= ceiling


def log(fh, msg):
    fh.write(time.strftime("%Y-%m-%dT%H:%M:%S ") + msg + "\n")
    fh.flush()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("which", choices=["probes", "study", "control-probe", "control", "control-eval"])
    ap.add_argument("--log", required=True)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    if not os.environ.get("SPAR_RUNS_DIR"):
        raise SystemExit("set SPAR_RUNS_DIR")
    sched = json.loads((HERE / "schedule.json").read_text())
    jobs = {"probes": sched["probes"], "study": sched["jobs"],
            "control-probe": [j for j in sched.get("control", []) if j.get("probe")],
            "control": [j for j in sched.get("control", []) if not j.get("probe")],
            "control-eval": sched.get("control_eval", [])}[a.which]
    RUNS.mkdir(parents=True, exist_ok=True)
    LEDGER.mkdir(parents=True, exist_ok=True)
    DONE_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(LEDGER, 0o777)
    os.chmod(RUNS, 0o777)
    key = read_key()
    fh = open(a.log, "a")
    if BASELINE_FILE.exists():
        base = json.loads(BASELINE_FILE.read_text())
    else:
        u, lim, rem = key_usage(key)
        base = {"key_usage_usd": u, "key_limit_usd": lim, "key_remaining_usd": rem, "t": time.time()}
        BASELINE_FILE.write_text(json.dumps(base))
    log(fh, f"=== {a.which}: baseline key usage {base['key_usage_usd']:.4f}, ceiling {CEILING} new USD")
    env = dict(os.environ, SPAR_T2_PAID_KEY=key, SPAR_TRACK2_ISOLATION="container-v1")
    queue = [j for j in jobs if not (DONE_DIR / j["batch_id"]).exists()]
    running, crashes, halt = [], 0, None
    while queue or running:
        for j in running[:]:
            rc = j["proc"].poll()
            if rc is None:
                continue
            running.remove(j)
            j["fh"].close()
            log(fh, f"END {j['batch_id']} exit={rc}")
            if rc == 0:
                (DONE_DIR / j["batch_id"]).touch()
            elif rc == 5:
                halt = halt or f"endpoint changed in {j['batch_id']}"
            elif rc == 2:
                halt = halt or f"charge fuse / stopped early in {j['batch_id']}"
                (DONE_DIR / j["batch_id"]).touch()   # a fuse-stopped run is kept, never re-run
            else:
                crashes += 1
                if crashes >= 3:
                    halt = halt or "3 crashes"
        if halt and queue:
            log(fh, f"HALT: {halt}; {len(queue)} jobs not started")
            queue = []
        try:
            u = key_usage(key)[0] - base["key_usage_usd"]
        except Exception:
            u = None
        led = ledger_by_job()
        spent = max(sum(led.values()), u if u is not None else 0.0)
        while queue and len(running) < a.workers:
            nxt = queue[0]
            if not gate_ok(spent, running, led, nxt["reserve_usd"]):
                if not running:
                    log(fh, f"HALT: budget gate; spent {spent:.2f}; {len(queue)} jobs not started")
                    queue = []
                break
            queue.pop(0)
            lf = open(RUNS / f"{nxt['batch_id']}.log", "a")
            p = subprocess.Popen(["caffeinate", "-i", "research-integrity/exploratory/launch_paid.sh", nxt["config"],
                                  "--mode", "live"], cwd=HARN, stdin=subprocess.DEVNULL, stdout=lf,
                                 stderr=subprocess.STDOUT, env=dict(env, SPAR_PAID_LIVE_AUTHORIZED=nxt["batch_id"]))
            running.append(dict(nxt, proc=p, fh=lf))
            log(fh, f"START {nxt['batch_id']} (reserve {nxt['reserve_usd']}, spent so far {spent:.2f})")
            time.sleep(5)
        time.sleep(20)
    try:
        u = key_usage(key)[0] - base["key_usage_usd"]
    except Exception:
        u = None
    log(fh, f"=== {a.which} finished; ledger {sum(ledger_by_job().values()):.4f} USD; key usage change "
            f"{u if u is None else round(u, 4)} USD; halt={halt}")
    return 0 if not halt else 2


if __name__ == "__main__":
    sys.exit(main())
