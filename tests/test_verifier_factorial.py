import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from verifier_factorial import prompt, answer_tokens


class FactorialTest(unittest.TestCase):
    def test_only_context_changes(self):
        j = {"task": "t", "query": "q", "chosen_index": 2,
             "shortlist": [{"rep": "first"}, {"rep": "second"}], "hit": True}
        block = "These are the candidate elements on the page:\n1. first\n2. second\n"
        self.assertEqual(prompt(j, "full").replace(block, ""), prompt(j, "chosen"))
        self.assertNotIn("first", prompt(j, "chosen"))
        j["hit"] = False
        self.assertEqual(prompt(j, "full").replace(block, ""), prompt(j, "chosen"))

    def test_answer_forms_must_be_single_tokens(self):
        class Tokenizer:
            def encode(self, s, **kwargs):
                return [1] if s in ("Yes", "yes") else [2, 3]
        self.assertEqual(answer_tokens(Tokenizer(), "yes"), [1])


if __name__ == "__main__":
    unittest.main()
