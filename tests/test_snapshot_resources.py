from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"code"))
from audit_snapshot_resources import resources


class ResourceTests(unittest.TestCase):
    def test_payloads_and_references_are_distinct(self):
        result = resources('<html><head><style></style><style>p{color:red}</style><link rel="stylesheet" href="x.css"><script src="x.js"></script><script>1+1</script></head><body><p style="color:red">x</p></body></html>')
        self.assertEqual(result["style_elements"],2)
        self.assertEqual(result["nonempty_style_elements"],1)
        self.assertEqual(result["stylesheet_links_with_href"],1)
        self.assertEqual(result["scripts_with_src"],1)
        self.assertEqual(result["nonempty_inline_scripts"],1)
        self.assertEqual(result["inline_style_attributes"],1)


if __name__ == "__main__":
    unittest.main()
