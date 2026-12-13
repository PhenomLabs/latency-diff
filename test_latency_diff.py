import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from latency_diff import main, compare, summary, read_sample


class Tests(unittest.TestCase):
    def test_nearest_rank(self):
        self.assertEqual(summary(list(range(100, 0, -1))),
                         dict(count=100, p50=50, p95=95, p99=99))

    def test_zero_and_exact_budget(self):
        row = next(compare({"a": [0]}, {"a": [20]}, 20, 1))
        self.assertEqual(row["status"], "OK")

    def test_unmatched_and_sparse(self):
        rows = compare({"a": [1], "b": [2]}, {"b": [300], "c": [1]}, 20, 20)
        self.assertEqual([r["status"] for r in rows], ["MISSING", "LOW_SAMPLE", "NEW"])

    def test_bad_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "sample.csv"
            for row in ["a,nan", "a,inf", "a,-1", "a", ",12", ""]:
                file.write_text("route,duration_ms\n" + row)
                with self.assertRaises(ValueError):
                    read_sample(file)

    def test_example(self):
        files = ["examples/before.csv", "examples/after.csv"]
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(files + ["--json"]), 1)
            self.assertEqual(json.loads(output.getvalue())[1]["delta_ms"], 35)
            self.assertEqual(main(files + ["--budget-ms", "35"]), 0)
            self.assertEqual(main(files + ["--min-samples", "101", "--strict"]), 1)
