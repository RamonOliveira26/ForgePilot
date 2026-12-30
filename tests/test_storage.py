import unittest
from forgepilot.storage import connect,transition,import_receipt


class Storage(unittest.TestCase):
    def test_state(self):
        db = connect(':memory:')
        self.addCleanup(db.close)
        with db:
            db.execute("INSERT INTO owner VALUES ('a')")
            db.execute("INSERT INTO run(id,owner) VALUES ('r','a')")
        for _ in range(2):
            transition(db,'a','r',0,'running','k')
            import_receipt(db,'k',{'tokens':None})
        self.assertRaises(ValueError,transition,db,'a','r',0,'running','duplicate')
        self.assertRaises(ValueError,transition,db,'a','r',1,'checking','k')
        transition(db,'a','r',1,'failed','two')
        self.assertRaises(ValueError,transition,db,'a','r',2,'running','three')
        self.assertEqual(db.execute('SELECT count(*) FROM outbox').fetchone()[0],2)

    def test_rollback_and_competing_writers(self):
        import tempfile
        from pathlib import Path
        from concurrent.futures import ThreadPoolExecutor
        import sqlite3
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'test.db'
            db=connect(path)
            with db:
                db.execute("INSERT INTO owner VALUES ('a')")
                db.execute("INSERT INTO run(id,owner) VALUES ('x','a')")
                db.execute("PRAGMA user_version=1")
                db.execute("DROP TABLE usage")
            db.close()
            db=connect(path)
            db.execute("CREATE TRIGGER fail BEFORE INSERT ON outbox BEGIN SELECT RAISE(ABORT,'failure'); END")
            with self.assertRaises(sqlite3.IntegrityError):
                transition(db,'a','x',0,'running','one')
            self.assertEqual(db.execute('SELECT version FROM run').fetchone(),(0,))
            db.execute("DROP TRIGGER fail")
            db.close()

            def attempt(key):
                local=connect(path)
                try:
                    transition(local,'a','x',0,'running',key)
                    return True
                except ValueError:
                    return False
                finally:
                    local.close()
            with ThreadPoolExecutor(max_workers=2) as executor:
                self.assertEqual(sum(executor.map(attempt,['one','two'])),1)
            db=connect(path)
            self.assertEqual(db.execute("SELECT seq FROM outbox").fetchall(),[(1,)])
            db.close()
