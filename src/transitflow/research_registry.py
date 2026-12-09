"""Durable local research-only registry. Never connected to production serving."""
import hashlib
import json
import sqlite3
from datetime import datetime,timezone
from contextlib import contextmanager
from .artifact_contract import verify,MAX_MODEL_BYTES
from .promotion import decide

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

class Registry:
    def __init__(self,path):
        self.path=str(path)
        with self.transaction() as db:
            db.execute("CREATE TABLE IF NOT EXISTS candidates(id TEXT PRIMARY KEY, model BLOB NOT NULL, report BLOB NOT NULL, report_hash TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS pointer(singleton INTEGER PRIMARY KEY CHECK(singleton=1), candidate TEXT REFERENCES candidates(id))")
            db.execute("INSERT OR IGNORE INTO pointer(singleton,candidate) VALUES(1,NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY, at TEXT NOT NULL, action TEXT NOT NULL, old_id TEXT, new_id TEXT, reason TEXT NOT NULL)")
    @contextmanager
    def transaction(self):
        db=sqlite3.connect(self.path,timeout=5,isolation_level=None)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()
    def register(self,model,report):
        if not isinstance(report,bytes) or not 0<len(report)<=4*1024*1024:
            raise ValueError("invalid report size")
        data=json.loads(report)
        manifest=verify(model,data)
        if data.get("native_roundtrip_verified") is not True:
            raise ValueError("missing round-trip evidence")
        ident=digest((manifest["sha256"]+digest(report)).encode())
        with self.transaction() as db:
            inserted=db.execute("INSERT OR IGNORE INTO candidates VALUES(?,?,?,?)",(ident,model,report,digest(report))).rowcount
            if inserted:
                self._audit(db,"REGISTER",None,ident,"trusted local research artifact")
        return ident
    def _audit(self,db,action,old,new,reason):
        db.execute("INSERT INTO audit(at,action,old_id,new_id,reason) VALUES(?,?,?,?,?)",
                   (datetime.now(timezone.utc).isoformat(),action,old,new,reason))
    def _verified(self,db,ident):
        row=db.execute("SELECT model,report,report_hash FROM candidates WHERE id=?",(ident,)).fetchone()
        if row is None:
            raise ValueError("unknown candidate")
        model,raw,rhash=row
        if digest(raw)!=rhash:
            raise ValueError("report integrity failure")
        report=json.loads(raw)
        manifest=verify(model,report)
        if digest((manifest["sha256"]+rhash).encode())!=ident or report.get("native_roundtrip_verified") is not True:
            raise ValueError("candidate integrity failure")
        return decide(report)
    def current(self):
        with self.transaction() as db:
            ident=db.execute("SELECT candidate FROM pointer WHERE singleton=1").fetchone()[0]
            if ident is not None:
                self._verified(db,ident)
            return {"research_candidate":ident,"production_promotion":False,"live_serving":False}
    def change(self,ident,*,expected,reason,rollback=False):
        if not isinstance(reason,str) or not 1<=len(reason.strip())<=500:
            raise ValueError("review reason required")
        if not isinstance(ident,str) or not ident:
            raise ValueError("candidate required")
        with self.transaction() as db:
            old=db.execute("SELECT candidate FROM pointer WHERE singleton=1").fetchone()[0]
            if old!=expected:
                raise ValueError("pointer changed; re-read before retry")
            if ident==old:
                raise ValueError("candidate already selected")
            if rollback and not db.execute("SELECT 1 FROM audit WHERE action IN ('SELECT','ROLLBACK') AND new_id=?",(ident,)).fetchone():
                raise ValueError("rollback target was never selected")
            decision=self._verified(db,ident)
            if not decision["research_candidate_eligible"]:
                raise ValueError("candidate blocked by current research policy")
            db.execute("UPDATE pointer SET candidate=? WHERE singleton=1",(ident,))
            self._audit(db,"ROLLBACK" if rollback else "SELECT",old,ident,reason.strip())
        return {"research_candidate":ident,"production_promotion":False,"live_serving":False}
    def history(self):
        with self.transaction() as db:
            return db.execute("SELECT seq,action,old_id,new_id,reason FROM audit ORDER BY seq").fetchall()

def main(argv=None):
    import argparse
    from pathlib import Path
    from .research_inference import read_bounded
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True)
    sub=p.add_subparsers(dest="command",required=True)
    add=sub.add_parser("register")
    add.add_argument("--model",required=True)
    add.add_argument("--report",required=True)
    sub.add_parser("current")
    sub.add_parser("history")
    for command in ("select","rollback"):
        c=sub.add_parser(command)
        c.add_argument("--candidate",required=True)
        c.add_argument("--expected",required=True,help="current candidate id or NONE")
        c.add_argument("--reason",required=True)
    a=p.parse_args(argv)
    Path(a.db).parent.mkdir(parents=True,exist_ok=True)
    registry=Registry(a.db)
    if a.command=="register":
        model=read_bounded(a.model,MAX_MODEL_BYTES)
        report=read_bounded(a.report,4*1024*1024)
        ident=registry.register(model,report)
        result={"registered":ident,"production_promotion":False,"live_serving":False}
    elif a.command=="current":
        result=registry.current()
    elif a.command=="history":
        result={"audit":registry.history(),"production_promotion":False}
    else:
        result=registry.change(a.candidate,expected=None if a.expected=="NONE" else a.expected,
                               reason=a.reason,rollback=a.command=="rollback")
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()
