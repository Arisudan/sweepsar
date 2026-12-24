import io
import json
import unittest
from contextlib import redirect_stdout

from sweepsar.cli import main


class CliJsonTests(unittest.TestCase):
    def test_square_json_output(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["square", "--center", "13.0827,80.2707", "--radius", "100", "--altitude", "50", "--speed", "10", "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertGreater(data["line_count"], 0)
        self.assertEqual(data["sorties"], [])


if __name__ == "__main__":
    unittest.main()
