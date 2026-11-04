import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import enhanced_similo as S


class LegacyTests(unittest.TestCase):
    def test_missing_versus_empty(self):
        self.assertEqual(S.string_distance(None,None),0)
        self.assertEqual(S.string_distance("",""),1)
        self.assertEqual(S.equal(None,None),0)
        self.assertEqual(S.equal("",""),1)

    def test_release_truncation_and_punctuation(self):
        self.assertEqual(S.string_distance("a"*49+"xx","a"*49+"yy"),1)
        self.assertEqual(S.string_distance("a-b","ab"),.66)
        self.assertEqual(len(S.units("😀")),2)

    def test_zero_integer_and_location(self):
        self.assertEqual(S.integer_distance(0,0),1)
        self.assertEqual(S.integer_distance(3,2),.66)

    def test_overlap_uses_bounding_union_and_containment(self):
        a={"location":[0,0],"dimension":[100,100]}
        self.assertTrue(S.overlap(a,a))
        b={"location":[2,2],"dimension":[100,100]}
        self.assertTrue(S.overlap(a,b))
        c={"location":[40,40],"dimension":[100,100]}
        self.assertFalse(S.overlap(a,c,.4)) # 3600/19600 < .4
        self.assertFalse(S.overlap(a,{"location":[200,200],"dimension":[10,10]}))

    def test_reverse_tie_order(self):
        self.assertEqual(S.descending([1,2,2,1]),[2,1,3,0])

    def test_prefix_and_suffix_word_matching(self):
        self.assertEqual(S.word_similarity("abc","abcdef"),.5)
        self.assertEqual(S.word_similarity("abcdef","abc"),1)

    def test_java_whitespace_boundaries(self):
        self.assertEqual(S.java_words(" abc def \n"),["","abc","def"])
        self.assertEqual(S.java_words(""),[""])
        self.assertEqual(S.java_words(" \n"),[])
        e={"location":[0,0],"dimension":[10,10],"text":"target","neighbor":None}
        neighbor={"location":[0,0],"dimension":[10,10],"text":"\n abc \n","neighbor":None}
        S.add_neighbors([e,neighbor])
        self.assertEqual(e["neighbor"],"abc")


if __name__ == "__main__":
    unittest.main()
