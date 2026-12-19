"""Exercise the simulator protocol independently of the RTL compiler."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import verify


class ArbiterTests(unittest.TestCase):
    def replay(self, output):
        with TemporaryDirectory() as tmp, patch.object(
            verify, "run", side_effect=["", output]
        ):
            return verify.simulate(verify.RTL, 1, Path(tmp))

    def test_priority_across_transitions(self):
        requests = [0, 8, 12, 15, 14, 8, 0]
        self.assertEqual(list(map(verify.reference, requests)), [0, 8, 4, 1, 2, 8, 0])

    def test_wide_vectors_include_boundaries(self):
        vectors = verify.vectors(16)
        self.assertEqual(vectors, verify.vectors(16))
        self.assertTrue({0, 65535, *(1 << i for i in range(16))} <= set(vectors))

    def test_valid_trace_with_banner(self):
        self.assertEqual(self.replay("start\nVECTOR 0 0\nVECTOR 1 1"), (2, []))

    def test_unknown_and_incorrect_grants(self):
        count, errors = self.replay("VECTOR 0 x\nVECTOR 1 0")
        self.assertEqual(count, 2)
        self.assertEqual(errors, [
            "request=0x0 expected=0x0 actual=0xx",
            "request=0x1 expected=0x1 actual=0x0",
        ])

    def test_reject_incomplete_and_reordered_traces(self):
        for output in ["VECTOR 0 0", "VECTOR 1 1\nVECTOR 0 0"]:
            with self.assertRaises(RuntimeError):
                self.replay(output)
