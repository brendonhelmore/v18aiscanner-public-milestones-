"""Synthetic tests only. All writes confined to fresh disposable test directories."""
import contextlib
import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
import sys
import threading
import concurrent.futures
import csv
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
import lab

def fixed():
    t=dict(job=1,run='fixture',data=[9,1,9],queue=True,secondary=False,scope='format-only',limit_ms=500)
    e=dict(events=['start','rows','audit','return','done'],kind_of_edit='format-only',run_id=['fixture',1],
           input_hash=lab.digest(lab.encode(t)),elapsed_ms=36,values=[1,9],queue=[1,9],
           output='id\n1\n9\n',receipt=['fixture',1],reported={'count':2,'review':2},passes=1,audit_io=True,interrupt=False)
    return t,e

class Tests(unittest.TestCase):
    def test_fixture_not_from_generator(self):
        t,e=fixed()
        self.assertEqual(lab.check(t,e),'eligible')

    def test_compound_failure(self):
        t,e=fixed()
        e['receipt']=['stale',1]
        e['reported']=None
        e['events'].remove('audit')
        for expected,field,value in [('sequence','events',fixed()[1]['events']),('freshness','receipt',['fixture',1]),('summary','reported',fixed()[1]['reported'])]:
            self.assertEqual(lab.check(t,e),expected)
            e[field]=value
        self.assertEqual(lab.check(t,e),'eligible')

    def test_racing_writers(self):
        with tempfile.TemporaryDirectory() as td:
            dbfile=Path(td)/'new.db'
            db=sqlite3.connect(dbfile)
            lab.initialise(db)
            db.close()
            start=threading.Barrier(2,timeout=5)
            def one():
                con=sqlite3.connect(dbfile,timeout=5,isolation_level=None)
                try:
                    start.wait()
                    return lab.transact(con,*fixed())
                finally:con.close()
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                jobs=[pool.submit(one) for _ in range(2)]
                self.assertEqual(sorted(j.result(timeout=10) for j in jobs),['eligible','integrity'])
            db=sqlite3.connect(dbfile)
            self.assertEqual(db.execute('select count(*) from results join completion using (id)').fetchone()[0],1)
            db.close()

    def test_rollback(self):
        for field,val,reason in [('audit_io',False,'integrity'),('interrupt',True,'interrupted')]:
            db=sqlite3.connect(':memory:',isolation_level=None)
            lab.initialise(db)
            t,e=fixed();e[field]=val
            self.assertEqual(lab.transact(db,t,e),reason)
            for name in ('results','completion'):
                self.assertEqual(db.execute('select count(*) from '+name).fetchone()[0],0)
            self.assertEqual(lab.transact(db,*fixed()),'eligible')
            db.close()

    def challenge(self,breakage):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            p=Path(td)/'test'
            lab.run(p,'smoke')
            lab.verify(p)
            if breakage=='csv':
                with (p/'counts.csv').open('a') as f:f.write('tamper\n')
            elif breakage=='metric':
                j=json.loads((p/'result.json').read_text())
                j['weak_faults_accepted']=0
                (p/'result.json').write_text(json.dumps(j))
            else:
                db=sqlite3.connect(p/'events.sqlite')
                with db:db.execute(breakage)
                db.close()
            with self.assertRaises(ValueError):lab.verify(p)
            with self.assertRaises(FileExistsError):lab.run(p,'smoke')

    def test_missing_receipt(self):self.challenge('DELETE FROM completion WHERE id=(SELECT min(id) FROM completion)')
    def test_altered_trial(self):self.challenge("UPDATE decisions SET record='{}' WHERE id=1")
    def test_stale_output(self):self.challenge("UPDATE results SET output='stale' WHERE id=(SELECT max(id) FROM results)")
    def test_truncation(self):self.challenge('DELETE FROM decisions WHERE id=240')
    def test_false_count(self):self.challenge('metric')
    def test_false_table(self):self.challenge('csv')
    def test_real_time_path_short(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            # Exercise the five-job pacing rule in a 24-job fixture.
            # One 24-second rehearsal, not a two-hour soak. Only in this test process.
            p=Path(td)/'short'
            try:
                lab.MODES["soak"]=24
                start=time.monotonic()
                lab.run(p,"soak")
                self.assertGreaterEqual(time.monotonic()-start,24)
                lab.verify(p)
            finally:lab.MODES["soak"]=7200
if __name__=='__main__':unittest.main(verbosity=2)
