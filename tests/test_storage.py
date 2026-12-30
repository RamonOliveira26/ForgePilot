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
