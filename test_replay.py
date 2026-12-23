import unittest
import json
from pathlib import Path
import replay

class PolicyTests(unittest.TestCase):
    def test_baselines(self):
        expected = json.loads((Path(__file__).parent / 'results.json').read_text())
        for kind, correct in [('old_limit',120),('strict_less',200),('inclusive_limit',240)]:
            got = replay.score(replay.baseline(kind))
            self.assertEqual(got, expected[kind])
            self.assertEqual(got['reviewer_correct'],correct)
    def test_off_by_one(self):
        reference = replay.baseline('inclusive_limit')
        strict = replay.baseline('strict_less')
        for uid, _, amount, limit, _ in replay.samples():
            self.assertEqual(reference[uid] != strict[uid],amount == limit)
    def test_missing_and_altered(self):
        pred = replay.baseline('inclusive_limit')
        del pred['P03-A']
        pred['P03-B']['amount_try'] = 39999
        got = replay.score(pred)
        self.assertEqual((got['missing_cases'],got['reviewer_correct'],got['amount_exact'],got['change_both_correct']),(1,239,238,39))
    def test_no_duplicate_prompts_by_id(self):
        self.assertEqual(len({p['id'] for p in replay.build_prompts()}),240)
    def test_unknown_id(self):
        with self.assertRaises(ValueError):
            replay.score({'unknown':{}})
