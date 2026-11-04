"""Deterministic tests of the actual correspondence and AX-view implementation.

Run: venv/bin/python -m unittest discover -s tests -v
Browser tests require the Playwright Chromium installation used by the experiments.
These tests establish fixture-level invariants, not invariance of every operator.
"""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import operators
import pages
import views
from axtree import AXEngine

HTML = '''<html data-mid="html"><body data-mid="body">
<main data-mid="main"><label data-mid="lab" for="search">Query</label>
<input data-mid="input" id="search" name="q" aria-describedby="help" data-cand="1">
<p id="help" data-mid="help">Enter a term</p>
<div data-mid="group"><button type="button" id="buy" class="action" data-mid="buy" data-cand="1">
<span data-mid="child">Purchase</span></button>
<button type="button" data-mid="cancel" data-cand="1">Cancel</button></div>
<a href="#search" data-mid="link" data-cand="1">Jump</a>
</main></body></html>'''


class CorrespondenceTests(unittest.TestCase):
    def test_all_operators_preserve_unique_existing_markers(self):
        for op in operators.OPS:
            for seed in range(5):
                with self.subTest(op=op, seed=seed):
                    root = pages.parse(HTML)
                    original = pages.by_mid(root)
                    operators.apply(op, root, original["buy"], seed, new_label="Checkout")
                    final = pages.by_mid(root)
                    self.assertEqual(set(original), set(final))
                    for mark in original:
                        self.assertIs(original[mark], final[mark])
                    marks = root.xpath('//@data-mid')
                    self.assertEqual(len(marks), len(set(marks)))
                    roundtrip = pages.by_mid(pages.parse(pages.serialise(root)))
                    self.assertEqual(set(original), set(roundtrip))
                    self.assertEqual(roundtrip["buy"].tag, "button")

    def test_seeded_transform_repeats_byte_for_byte(self):
        for op in operators.OPS:
            outputs = []
            for _ in range(2):
                root = pages.parse(HTML)
                operators.apply(op, root, pages.by_mid(root)["buy"], 7, new_label="Checkout")
                outputs.append(pages.serialise(root))
            self.assertEqual(*outputs, msg=op)

    def test_attr_rewrites_idrefs_and_fragment_links(self):
        root = pages.parse(HTML)
        m = pages.by_mid(root)
        operators.apply("ATTR", root, m["buy"], 0)
        self.assertNotEqual(m["input"].get("id"), "search")
        self.assertEqual(m["lab"].get("for"), m["input"].get("id"))
        self.assertEqual(m["input"].get("aria-describedby"), m["help"].get("id"))
        self.assertEqual(m["link"].get("href"), "#" + m["input"].get("id"))

    def test_gold_and_interactive_unit_mapping(self):
        root = pages.parse(HTML)
        self.assertTrue(views.hit(root, "child", ["buy"]))
        self.assertTrue(views.hit(root, "buy", ["child"]))
        self.assertFalse(views.hit(root, "group", ["child"]))
        self.assertFalse(views.hit(root, "cancel", ["buy"]))
        self.assertFalse(views.hit(root, None, ["buy"]))
        self.assertFalse(views.hit(root, "missing", ["buy"]))

    def test_markers_not_in_grounder_dom_representations(self):
        for c in views.dom_candidates(pages.parse(HTML)):
            for key in ("mindact", "rawdom"):
                for hidden in pages.META_ATTRS:
                    self.assertNotIn(hidden, c[key])


def node(nid, role, parent=None, children=(), name="", mark=None, ignored=False, props=None):
    return dict(id=nid, role=role, parent=parent, children=list(children), name=name,
                mark=mark, ignored=ignored, props=props or {}, value="")


class CanonicalizationTests(unittest.TestCase):
    def setUp(self):
        self.nodes = [node("1", "RootWebArea", children=["2"]),
                      node("2", "generic", "1", ["3", "4"]),
                      node("3", "button", "2", name=" Buy\n now ", mark="buy"),
                      node("4", "button", "2", name="Cancel", mark="cancel")]

    def sig(self, nodes, **kwargs):
        return views.ax_signature(views.ax_view(nodes), **kwargs)

    def test_backend_ids_and_input_order_are_irrelevant(self):
        new = copy.deepcopy(self.nodes)
        for n in new:
            n["id"] = "x" + n["id"]
            n["parent"] = "x" + n["parent"] if n["parent"] else None
            n["children"] = ["x" + c for c in n["children"]]
        self.assertEqual(self.sig(self.nodes), self.sig(list(reversed(new))))

    def test_ignored_wrapper_flattening_and_whitespace(self):
        new = copy.deepcopy(self.nodes)
        new[1].update(role="none", ignored=True)
        new[2]["name"] = "Buy now"
        self.assertEqual(self.sig(self.nodes), self.sig(new))
        self.assertEqual([n["parent"] for n in views.ax_view(new)], [None, 0, 0])

    def test_order_role_label_value_and_state_are_detected(self):
        for field, value in [("role", "link"), ("name", "Pay"), ("value", "new"),
                             ("props", {"disabled": True})]:
            new = copy.deepcopy(self.nodes)
            new[2][field] = value
            self.assertNotEqual(self.sig(self.nodes), self.sig(new), msg=field)
        new = copy.deepcopy(self.nodes)
        new[1]["children"].reverse()
        self.assertNotEqual(self.sig(self.nodes), self.sig(new))

    def test_pointed_vs_unpointed_signature(self):
        new = copy.deepcopy(self.nodes)
        new[2]["mark"] = "different-correspondence"
        self.assertNotEqual(self.sig(self.nodes), self.sig(new))
        self.assertEqual(self.sig(self.nodes, with_marks=False), self.sig(new, with_marks=False))

    def test_state_property_insertion_order_is_irrelevant(self):
        a, b = copy.deepcopy(self.nodes), copy.deepcopy(self.nodes)
        a[2]["props"] = dict(disabled=True, pressed="true")
        b[2]["props"] = dict(pressed="true", disabled=True)
        self.assertEqual(self.sig(a), self.sig(b))


class ChromiumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = AXEngine()

    @classmethod
    def tearDownClass(cls):
        cls.engine.close()

    def sig(self, html):
        return views.ax_signature(views.ax_view(self.engine.ax(html)))

    def test_reload_and_attr_are_equal_on_controlled_fixture(self):
        baseline = self.sig(HTML)
        self.assertEqual(baseline, self.sig(HTML))
        root = pages.parse(HTML)
        operators.apply("ATTR", root, pages.by_mid(root)["buy"], 0)
        self.assertEqual(baseline, self.sig(pages.serialise(root)))

    def test_relabel_changes_frontier(self):
        root = pages.parse(HTML)
        operators.apply("RELABEL", root, pages.by_mid(root)["buy"], 0, new_label="Checkout")
        self.assertNotEqual(self.sig(HTML), self.sig(pages.serialise(root)))

    def test_hidden_target_is_not_an_ax_candidate(self):
        root = pages.parse(HTML)
        pages.by_mid(root)["buy"].set("style", "display:none")
        cands = views.ax_candidates(views.ax_view(self.engine.ax(pages.serialise(root))))
        self.assertNotIn("buy", {c["mark"] for c in cands})
        self.assertNotIn("child", {c["mark"] for c in cands})


if __name__ == "__main__":
    unittest.main()
