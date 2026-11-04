import json
from pathlib import Path
import sqlite3
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"code"))
import reader_retrieval_control as R


class ReaderPreparationTests(unittest.TestCase):
    def test_prompt_contains_representations_only(self):
        prompt=R.reader_prompt("task","step",["first","second"])
        self.assertIn("A. first\nB. second",prompt)
        self.assertNotIn("hit",prompt)
        self.assertIn("letter",prompt)

    def test_duplicate_dom_markers_keep_distinct_ax_candidates(self):
        db=sqlite3.connect(":memory:")
        db.execute("CREATE TABLE scores (key TEXT PRIMARY KEY,score REAL)")
        pool=[{"mark":str(i),"rep":f"representation {i}"} for i in range(17)]
        pool[-1]["mark"]="0"
        scores=[100.]+[float(i) for i in range(1,16)]+[99.]
        for c,s in zip(pool,scores):
            key=R.text_digest(json.dumps([R.CE.MODEL,R.CE.REVISION,"mps","fp32",512,"query",c["rep"]]))
            db.execute("INSERT INTO scores VALUES (?,?)",(key,s))
        order=sorted(sorted(range(17),key=lambda i:(-scores[i],i))[:15])
        expected=[pool[i] for i in order]
        record={"shortlist_marks":[c["mark"] for c in expected]}
        got=R.ce_shortlist(db,"query",pool,"rep",record)
        self.assertEqual(got,expected)
        self.assertEqual(got[0]["mark"],got[-1]["mark"])
        self.assertNotEqual(got[0]["rep"],got[-1]["rep"])
        db.close()


if __name__=="__main__":unittest.main()
