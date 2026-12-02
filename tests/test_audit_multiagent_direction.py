import unittest
import json
from pathlib import Path

from audit_multiagent_direction import direction_candidates


class DirectionAuditTests(unittest.TestCase):
    def test_flags_falling_text_when_recorded_position_rises(self):
        raw = {"trace": {"trace_id": "TR-1"}, "messages": [{
            "message_id": "M-1", "sender_execution_id": "X-1",
            "message_content": "Accumulator Pressure Loss dropped to 3%.",
            "payload": {"old_position": {"Accumulator Pressure Loss": 0.006},
                        "position": {"Accumulator Pressure Loss": 0.034}},
        }]}
        hits = direction_candidates(raw)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["message_direction"], "falling")
        self.assertEqual(hits[0]["recorded_position"], 0.034)

    def test_does_not_call_consistent_falling_text_a_mismatch(self):
        raw = {"messages": [{
            "message_content": "Accumulator Pressure Loss dropped to 3%.",
            "payload": {"old_position": {"Accumulator Pressure Loss": 0.06},
                        "position": {"Accumulator Pressure Loss": 0.03}},
        }]}
        self.assertEqual(direction_candidates(raw), [])

    def test_ignores_a_direction_word_about_a_different_hypothesis(self):
        raw = {"messages": [{
            "message_content": "Normal Operation is 70%, while Seal Failure dropped to 10%.",
            "payload": {"old_position": {"Normal Operation": 0.60, "Seal Failure": 0.12},
                        "position": {"Normal Operation": 0.70, "Seal Failure": 0.10}},
        }]}
        self.assertEqual(direction_candidates(raw), [])

    def test_preserves_a_reviewed_ida11_mismatch_without_raw_trace_data(self):
        fixture = Path(__file__).parent / "fixtures" / "ida11-reviewed-direction-mismatch.json"
        hits = direction_candidates(json.loads(fixture.read_text()))
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["trace_id"], "TR-20261104152852-5d046205")
        self.assertEqual(hits[0]["message_id"], "M-009")
        self.assertEqual(hits[0]["hypothesis"], "Accumulator Pressure Loss")
        self.assertEqual(hits[0]["message_direction"], "falling")


if __name__ == "__main__":
    unittest.main()
