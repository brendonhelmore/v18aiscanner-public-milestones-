"""Separate synthetic test of release visibility. Observer uses a different DB connection."""
import sqlite3
import tempfile
from pathlib import Path
import sys
import json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lab
from verify_tests import fixed

def visible(reader,t,e):
    # Only report completion if one matching record, decision and result are visible together.
    expected=lab.digest(lab.encode([t,e]))
    rows=reader.execute("""SELECT output,summary,checksum,record
        FROM results JOIN completion USING(id) JOIN decisions USING(id) WHERE id=?""",(t['job'],)).fetchall()
    if len(rows)!=1:return False
    output,summary,checksum,record=rows[0]
    d=json.loads(record)
    return (d['run']==t['run'] and d['id']==t['job'] and d['decision']=='eligible'
            and d['evidence']==checksum==expected and output==e['output'] and summary==lab.encode(e['reported']))

def test_case(kind):
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'pair.db'
        a=sqlite3.connect(f,isolation_level=None)
        lab.initialise(a)
        reader=sqlite3.connect(f.as_uri()+'?mode=ro',uri=True,isolation_level=None)
        try:
            t,e=fixed()
            if kind=='receipt error':e['audit_io']=False
            if kind=='stop after insert':e['interrupt']=True
            if kind=='no finish':e['events'].remove('audit')
            a.execute("BEGIN IMMEDIATE")
            verdict=lab.transact(a,t,e)
            d=lab.encode(dict(id=t['job'],run=t['run'],decision=verdict,evidence=lab.digest(lab.encode([t,e]))))
            a.execute('INSERT INTO decisions VALUES(?,?,?)',(t['job'],d,lab.digest(lab.ZERO+d)))
            before=visible(reader,t,e)
            if kind=='outer rollback':a.rollback()
            else:a.commit()
            after=visible(reader,t,e)
            if before or after!=(kind=='valid'):raise RuntimeError('unexpected visibility')
            print(kind,'| precommit:',before,'| after transaction:',after)
        finally:reader.close();a.close()

if __name__=='__main__':
    for k in ('valid','receipt error','stop after insert','outer rollback','no finish'):test_case(k)
