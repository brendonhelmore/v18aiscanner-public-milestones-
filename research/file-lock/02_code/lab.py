"""Offline test bench for a synthetic batch contract. No plugins or user code."""
import argparse
import collections
import concurrent.futures
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import random
import shutil
import sqlite3
import sys
import time
import uuid

# Only the simulator sees a mutation label. The judge receives evidence and a ticket.
GOOD = ("empty", "single", "mixed", "no_queue", "two_pass", "duplicate_input")
FAULT = ("no_finish", "missing_return", "early_done", "no_csv", "stale_csv",
         "drop_item", "bad_count", "missing_review", "duplicate_review",
         "unapproved_delta", "wrong_input", "no_start", "bad_second_pass",
         "queue_failed", "timeout", "partial_csv", "audit_failure", "interrupted")
ALL = GOOD + FAULT
SEED = 22052026
MODES = {"smoke": 240, "fast": 28800, "soak": 7200}
WORKERS = 5
ZERO = "0" * 64

def encode(obj):
    return json.dumps(obj, ensure_ascii=True, separators=(",", ":"), sort_keys=True)

def digest(v):
    return hashlib.sha256(v.encode() if isinstance(v, str) else v).hexdigest()

def ticket(number, kind, run, seed=SEED):
    r = random.Random(seed+number)
    # One ticket per scenario second. Repeat a two-hour ramp/load/taper cycle.
    minute = ((number-1)//60) % 120
    ceiling = 4+min(minute,119-minute)//2
    count = 0 if kind=="empty" else 1 if kind=="single" else r.randrange(3,ceiling+1)
    items = r.sample(range(100,999),count)
    if kind=="duplicate_input":
        items.extend(items[:2])
    return dict(job=number, run=run, data=items, queue=kind!="no_queue",
                secondary=kind in ("two_pass","bad_second_pass"),
                scope="format-only", limit_ms=500)

def write_csv(values):
    stream = io.StringIO()
    w = csv.writer(stream, lineterminator="\n")
    w.writerow(["id"])
    w.writerows([[n] for n in values])
    return stream.getvalue()

def simulate(ticket, kind):
    # Data only. These stand-ins never call an external program or a model.
    source = list(dict.fromkeys(ticket["data"]))
    values = sorted(source)
    queued = values.copy() if ticket["queue"] else []
    uid = [ticket["run"],ticket["job"]]
    e = dict(events=["start","rows","audit","return","done"],kind_of_edit="format-only",
             run_id=uid, input_hash=digest(encode(ticket)), elapsed_ms=len(values)+5,
             values=values.copy(), queue=queued, output=write_csv(values),
             receipt=uid.copy(), reported={"count":len(values),"review":len(queued)},
             passes=2 if ticket["secondary"] else 1,
             audit_io=True, interrupt=False)
    if kind=="no_finish": e["events"].remove("audit")
    elif kind=="missing_return": e["reported"]=None
    elif kind=="early_done": e["events"]=["start","done","rows","audit","return"]
    elif kind=="no_csv": e["output"]=None
    elif kind=="stale_csv": e["receipt"]=["earlier",ticket["job"]]
    elif kind=="drop_item": e["values"].pop()
    elif kind=="bad_count": e["reported"]["count"]+=1
    elif kind=="missing_review": e["queue"].pop()
    elif kind=="duplicate_review": e["queue"].append(queued[0])
    elif kind=="unapproved_delta": e["kind_of_edit"]="unapproved"
    elif kind=="wrong_input": e["input_hash"]=digest("other")
    elif kind=="no_start": e["events"].remove("start")
    elif kind=="bad_second_pass": e["passes"]=1
    elif kind=="queue_failed": e["events"]=["start","rows","queue_error"]
    elif kind=="timeout":
        e["elapsed_ms"]=501
        e["events"]=["start","timeout"]
    elif kind=="partial_csv": e["output"]=e["output"][:-4]
    elif kind=="audit_failure": e["audit_io"]=False
    elif kind=="interrupted": e["interrupt"]=True
    elif kind not in GOOD: raise ValueError("unknown scenario")
    return e

def check(t,e):
    # No scenario name or expected verdict is available at this boundary.
    want=sorted(set(t["data"]))
    queue=want if t["queue"] else []
    if e["run_id"]!=[t["run"],t["job"]] or e["input_hash"]!=digest(encode(t)):return "identity"
    if e["kind_of_edit"]!=t["scope"]:return "scope"
    if not 0 <= e["elapsed_ms"] <= t["limit_ms"]:return "deadline"
    if e["events"]!=["start","rows","audit","return","done"]:return "sequence"
    if e["output"]!="id\n"+"".join(str(v)+"\n" for v in want):return "csv"
    if e["receipt"]!=e["run_id"]:return "freshness"
    if e["values"]!=want or e["queue"]!=queue:return "reconcile"
    if e["passes"]!=1+int(t["secondary"]):return "passes"
    if e["reported"]!={"count":len(want),"review":len(queue)}:return "summary"
    return "eligible"

def initialise(db):
    db.executescript("""
    PRAGMA synchronous=FULL;
    CREATE TABLE results(id INTEGER PRIMARY KEY, output TEXT NOT NULL, summary TEXT NOT NULL);
    CREATE TABLE completion(id INTEGER PRIMARY KEY, checksum TEXT NOT NULL, writable INTEGER NOT NULL CHECK(writable=1));
    CREATE TABLE decisions(id INTEGER PRIMARY KEY, record TEXT NOT NULL, chain TEXT NOT NULL);
    """)

class SimulatedStop(Exception):
    pass

def transact(db,t,e):
    verdict=check(t,e)
    if verdict!="eligible":return verdict
    i=t["job"]
    db.execute("SAVEPOINT attempt")
    try:
        db.execute("INSERT INTO results VALUES(?,?,?)",(i,e["output"],encode(e["reported"])))
        if e["interrupt"]:raise SimulatedStop()
        # A real SQLite CHECK failure tests roll-back after the output insert.
        db.execute("INSERT INTO completion VALUES (?,?,?)",(i,digest(encode([t,e])),int(e["audit_io"])))
    except (SimulatedStop,sqlite3.IntegrityError) as exc:
        db.execute("ROLLBACK TO attempt")
        verdict="interrupted" if isinstance(exc,SimulatedStop) else "integrity"
    finally:
        db.execute("RELEASE attempt")
    return verdict

def produce(block):
    out=[]
    for n,k,r,seed in block:
        t=ticket(n,k,r,seed)
        out.append((n,k,t,simulate(t,k)))
    return out

def schedule(total,seed):
    rng=random.Random(seed)
    kinds=[]
    for i in range(total//len(ALL)):
        part=list(ALL)
        rng.shuffle(part)
        kinds.extend(part)
    return kinds

def inspect(db,run,total,tip,seed):
    if db.execute("PRAGMA integrity_check").fetchone()!=("ok",):raise ValueError("database integrity")
    kinds=schedule(total,seed)
    checks=collections.defaultdict(collections.Counter)
    parent=ZERO
    count=0
    summary=collections.Counter()
    schema="""SELECT d.id,d.record,d.chain,r.output,r.summary,a.checksum
    FROM decisions d LEFT JOIN results r ON d.id=r.id
    LEFT JOIN completion a ON d.id=a.id ORDER BY d.id"""
    for i,record,link,output,report,receipt in db.execute(schema):
        count+=1
        if i!=count or count>total or link!=digest(parent+record):raise ValueError("sequence or chain")
        parent=link
        k=kinds[i-1];t=ticket(i,k,run,seed);e=simulate(t,k)
        obj=json.loads(record)
        if obj["id"]!=i or obj["case"]!=k or obj["run"]!=run or obj["evidence"]!=digest(encode([t,e])):
            raise ValueError("event mismatch")
        if obj["weak"]!=("done" in e["events"]):raise ValueError("wrong control")
        expected_reason=check(t,e)
        if expected_reason=="eligible":
            if e["interrupt"]:expected_reason="interrupted"
            elif not e["audit_io"]:expected_reason="integrity"
        if obj["decision"]!=expected_reason:raise ValueError("inconsistent decision")
        ok=obj["decision"]=="eligible"
        checks[k].update({"trials":1,"done_only":int(obj["weak"]),"accepted":int(ok),"held":int(not ok)})
        if ok!=(k in GOOD):raise ValueError("oracle disagrees")
        if ok:
            if (output,report,receipt)!=(e["output"],encode(e["reported"]),obj["evidence"]):
                raise ValueError("receipt mismatch")
        elif any(v is not None for v in (output,report,receipt)):raise ValueError("rejected material visible")
        summary["accepted" if ok else "held"]+=1
    if count!=total or parent!=tip:raise ValueError("missing trial or tip mismatch")
    for table in ("completion","results"):
        if db.execute("SELECT count(*) FROM "+table).fetchone()[0]!=summary["accepted"]:
            raise ValueError("orphan row")
    return dict(summary),checks

def verify_counts(path,checks,report):
    if sum(checks[k]["done_only"] for k in FAULT)!=report["weak_faults_accepted"]:
        raise ValueError("inconsistent control total")
    with (path/"counts.csv").open(encoding="utf8",newline="") as f:
        rows=list(csv.reader(f))
    header=["case","expected","trials","done_only_accept","gate_accept","gate_hold"]
    expected=[[k,"accept" if k in GOOD else "hold"]+
        [str(checks[k][key]) for key in ("trials","done_only","accepted","held")] for k in ALL]
    if rows!=[header]+expected:raise ValueError("published table inconsistent")

def verify(path):
    with open(path/"result.json",encoding="utf8") as f:report=json.load(f)
    if digest(Path(__file__).read_bytes())!=report["lab_sha256"]:raise ValueError("different lab version")
    if report["trials"]!=MODES[report["mode"]]:raise ValueError("size")
    db=sqlite3.connect((path/"events.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
    try:
        totals,checks=inspect(db,report["run"],report["trials"],report["tip"],report["seed"])
        verify_counts(path,checks,report)
        if report["release"]!="HOLD" or report["scenario_seconds"]!=report["trials"]:
            raise ValueError("invalid run metadata")
        if totals!=report["totals"]:raise ValueError("counts")
    finally:db.close()
    print("Verified results and complete chain", totals)

def run(path,mode,seed=SEED):
    if shutil.disk_usage(path.parent).free<150*1024*1024:
        raise OSError("require 150 MiB free")
    path.mkdir(mode=0o700,exist_ok=False)
    r=uuid.uuid4().hex
    total=MODES[mode]
    kinds=schedule(total,seed)
    started=time.monotonic()
    db=sqlite3.connect(path/"events.sqlite",isolation_level=None)
    initialise(db)
    chain=ZERO
    counter=collections.defaultdict(collections.Counter)
    batch=5 if mode=="soak" else 120
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
            for start in range(0,total,batch):
                jobs=[(n+1,kinds[n],r,seed) for n in range(start,min(total,start+batch))]
                blocks=[jobs[i::WORKERS] for i in range(WORKERS)]
                futures=[pool.submit(produce,x) for x in blocks]
                work=sorted(row for future in futures for row in future.result(timeout=15))
                db.execute("BEGIN IMMEDIATE")
                try:
                    for n,k,t,e in work:
                        verdict=transact(db,t,e)
                        weak="done" in e["events"]
                        row=dict(id=n,run=r,case=k,weak=weak,decision=verdict,evidence=digest(encode([t,e])))
                        record=encode(row)
                        chain=digest(chain+record)
                        db.execute("INSERT INTO decisions VALUES(?,?,?)",(n,record,chain))
                        c=counter[k]
                        c["trials"]+=1
                        c["done_only"]+=int(weak)
                        c["accepted"]+=int(verdict=="eligible")
                        c["held"]+=int(verdict!="eligible")
                    db.commit()
                except BaseException:
                    db.rollback()
                    raise
                if mode=="soak":
                    time.sleep(max(0,started+start+len(jobs)-time.monotonic()))
                    if (start+len(jobs))%300==0:print("seconds",start+len(jobs),flush=True)
        run_secs=time.monotonic()-started
        totals,checks=inspect(db,r,total,chain,seed)
        with (path/"counts.csv").open("x",newline="",encoding="utf8") as f:
            w=csv.writer(f)
            w.writerow(["case","expected","trials","done_only_accept","gate_accept","gate_hold"])
            for k in ALL:w.writerow([k,"accept" if k in GOOD else "hold",*[counter[k][key] for key in ("trials","done_only","accepted","held")]])
        report=dict(mode=mode,run=r,seed=seed,trials=total,scenario_seconds=total,workers=WORKERS,
            simulation_elapsed_s=round(run_secs,4),including_verification_s=round(time.monotonic()-started,4),
            python=platform.python_version(),sqlite=sqlite3.sqlite_version,lab_sha256=digest(Path(__file__).read_bytes()),
            totals=totals,tip=chain,weak_faults_accepted=sum(counter[k]["done_only"] for k in FAULT),
            result="PASS for this synthetic schedule only",release="HOLD")
        verify_counts(path,checks,report)
        with (path/"result.json").open("x") as f:json.dump(report,f,indent=2)
        print(json.dumps(report,indent=2))
    finally:db.close()

if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=[*MODES,"verify"])
    parser.add_argument("directory",type=Path)
    parser.add_argument("--seed",type=int,default=SEED)
    opts=parser.parse_args()
    if opts.mode=="verify":verify(opts.directory)
    else:run(opts.directory,opts.mode,opts.seed)
