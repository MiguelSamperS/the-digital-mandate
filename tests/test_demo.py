import json
from pathlib import Path
import unittest
from demo import eligible, propose, review

class DemoTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((Path(__file__).resolve().parents[1] / 'examples/sandbox.json').read_text())
    def test_no_false_consensus_or_decision(self):
        result = review(self.data)
        self.assertEqual(result['shared_compatible_options'], [])
        self.assertIsNone(result['decision'])
        self.assertEqual(result['status'], 'no_unanimously_compatible_option')
    def test_revoked_mandate(self):
        self.data['mandates'][2]['active'] = False
        self.assertEqual(review(self.data)['shared_compatible_options'], ['C'])
        self.assertEqual(propose(self.data['mandates'][2], self.data['options'])['status'], 'abstain')
    def test_forbidden_and_missing_authority(self):
        m = self.data['mandates'][0]
        m['forbidden'] = ['reading']
        self.assertFalse(eligible(m, self.data['options'][0]))
        m['authorized_actions'] = []
        self.assertEqual(propose(m, self.data['options'])['status'], 'abstain')
    def test_empty_group(self):
        self.data['mandates'] = []
        self.assertEqual(review(self.data)['shared_compatible_options'], [])
        self.assertIsNone(review(self.data)['decision'])
