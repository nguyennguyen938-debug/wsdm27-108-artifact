from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from capture_reprobreak import parse_selector, locate, MARK_AND_FREEZE
from axtree import AXEngine
import views


class ParsingTests(unittest.TestCase):
    def test_template_without_eval(self):
        self.assertEqual(parse_selector('cy.get(`[style="top: ${GRID_ROW_HEIGHT * 2}px;"]`)',
                                        'const GRID_ROW_HEIGHT = 35;'), '[style="top: 70px;"]')

    def test_reject_code_and_truncated_pairs(self):
        for s in ['cy.get(`${process.exit()}`)', 'cy.get(`truncated', 'cy.get("a").click()',
                  'cy.get(selector)']:
            with self.subTest(s=s), self.assertRaises(ValueError):
                parse_selector(s, '')


class LiveExtractionTests(unittest.TestCase):
    def test_live_and_frozen_fixture_and_nth(self):
        engine = AXEngine(viewport={"width": 1200, "height": 1020})
        try:
            page = engine.ctx.new_page()
            page.set_content('<html><head><style>.gone{display:none}</style></head><body>'
                             '<div class="cell"><button>One</button></div>'
                             '<div class="cell"><button>Two</button></div>'
                             '<button class="gone">Hidden</button></body></html>')
            self.assertEqual(locate(page, '.cell:nth(1) button').inner_text(), 'Two')
            html = page.evaluate(MARK_AND_FREEZE)
            live = engine.ax('', page=page)
            frozen = engine.ax(html)
            self.assertEqual(views.ax_signature(views.ax_view(live)), views.ax_signature(views.ax_view(frozen)))
            self.assertFalse(page.is_closed())
            page.close()
        finally:
            engine.close()


if __name__ == '__main__':
    unittest.main()
