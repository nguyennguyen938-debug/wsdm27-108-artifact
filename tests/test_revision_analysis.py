import sys
from pathlib import Path
import unittest
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from analyze_verifier_factorial import auc
from analyze_task_channel import metrics
from validate_reprobreak import identity, mapping
import calibrate_release_edits as C
import pages


class AnalysisTests(unittest.TestCase):
    def test_auc_direction_and_ties(self):
        y=np.array([True,False])
        self.assertEqual(auc(y,np.array([1.,0.])),1.)
        self.assertEqual(auc(y,np.array([0.,1.])),0.)
        self.assertEqual(auc(y,np.array([.5,.5])),.5)
        self.assertTrue(np.isnan(auc(np.array([True]),np.array([1.]))))

    def test_retention_is_ratio_of_paired_counts(self):
        m=metrics([10,8,4,2,2])
        self.assertEqual(m["quoted_retention"],.5)
        self.assertEqual(m["lf2_retention"],1.)
        self.assertEqual(m["retention_difference"],.5)

    def test_release_identity_ignores_mark_and_style_serialization(self):
        old=pages.parse('<html><body><div id="grid3"><div class="slick-row" style="top:35px"><div class="slick-cell l2" data-mid="1">Task</div></div></div></body></html>')
        new=pages.parse('<html><body><div id="grid3"><div class="slick-row" style="top: 35px;"><div class="slick-cell l2" data-mid="9">Task</div></div></div></body></html>')
        self.assertEqual(identity(old,"1"),identity(new,"9"))
        self.assertEqual(mapping(old,new)["9"],"1")
        new.xpath('//*[@id="grid3"]')[0].set("id","grid4")
        self.assertNotEqual(identity(old,"1"),identity(new,"9"))

    def test_calibrated_sampling_preserves_markers_and_repeats(self):
        html='<html><body><div data-mid="9" style="top:1px">Task</div></body></html>'
        a,b=pages.parse(html),pages.parse(html)
        # Explicit action/probability pair, as stored in the calibration manifest.
        rates={C.bucket("div","style","top:1px"):[(["cssom"],1.0)]}
        ea=C.apply(a,"/fixture",3,rates,{"9":"top: 1px;"})
        eb=C.apply(b,"/fixture",3,rates,{"9":"top: 1px;"})
        self.assertEqual(ea,eb)
        self.assertEqual(pages.serialise(a),pages.serialise(b))
        self.assertEqual(pages.by_mid(a)["9"].get("style"),"top: 1px;")
        self.assertEqual(set(pages.by_mid(a)),{"9"})

    def test_style_value_change_not_serialization(self):
        self.assertIsNone(C.action("style","top:1px","top: 2px;","top: 1px;"))
        self.assertEqual(C.action("style","top:1px","top: 1px;","top: 1px;"),["cssom"])


if __name__=="__main__":
    unittest.main()
