from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"code"))
import pages
from probe_reprobreak_menu_states import menu_mapping


class MenuMappingTests(unittest.TestCase):
    def test_added_wrapper_only_affects_correspondence_copy(self):
        old = pages.parse('<html><body><div data-mid="1"><span data-mid="2">Sort</span></div></body></html>')
        new = pages.parse('<html><body><div data-mid="8"><div class="slick-menu-command-list" data-mid="9"><span data-mid="10">Sort</span></div></div></body></html>')
        before = pages.serialise(new)
        mapping, removed = menu_mapping(old,new)
        self.assertEqual(mapping["10"],"2")
        self.assertIsNone(mapping["9"])
        self.assertEqual(removed,["9"])
        self.assertEqual(pages.serialise(new),before)

    def test_changed_text_does_not_map_by_path_alone(self):
        old = pages.parse('<html><body><span data-mid="1">Sort</span></body></html>')
        new = pages.parse('<html><body><span data-mid="2">Delete</span></body></html>')
        mapping,_ = menu_mapping(old,new)
        self.assertIsNone(mapping["2"])


if __name__ == "__main__":
    unittest.main()
