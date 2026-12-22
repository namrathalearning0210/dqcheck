"""Regression checks for the examples shown on the project homepage."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from dqcheck.cli import main


class ExampleTests(unittest.TestCase):
    def run_example(self, *args):
        output = StringIO()
        with redirect_stdout(output):
            status = main(list(args))
        return status, output.getvalue()

    def test_missing_input_stops_before_writing_a_report(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'missing-example.csv'
            report = path.with_suffix('.md')
            errors = StringIO()
            with redirect_stderr(errors):
                status, output = self.run_example(str(path), '--output', str(report),
                                                  '--fail-on', 'never')
            self.assertEqual(status, 2)
            self.assertEqual(output, '')
            self.assertIn('File not found', errors.getvalue())
            self.assertIn(path.name, errors.getvalue())
            self.assertNotIn('Traceback', errors.getvalue())
            self.assertFalse(report.exists())

    def test_repeated_key_with_different_amounts(self):
        path = Path(__file__).resolve().parents[1] / 'examples' / 'orders.csv'
        status, report = self.run_example(str(path), '--key', 'order_id')
        self.assertEqual(status, 1)
        self.assertIn('key_duplicate', report)
        self.assertNotIn('duplicate_rows', report)

    def test_corrected_orders(self):
        path = Path(__file__).resolve().parents[1] / 'examples' / 'orders_corrected.csv'
        status, report = self.run_example(str(path), '--key', 'order_id')
        self.assertEqual(status, 0)
        self.assertIn('No issues found.', report)

    def test_warn_threshold_and_report_file(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'missing.csv'
            path.write_text('id,amount\n1,10\n2,\n3,30\n', encoding='utf-8')
            report = path.with_suffix('.md')
            self.assertEqual(self.run_example(str(path))[0], 0)
            status, text = self.run_example(str(path), '--fail-on', 'warn',
                                            '--output', str(report))
            self.assertEqual(status, 1)
            self.assertIn('high_nulls', text)
            self.assertEqual(report.read_text(encoding='utf-8'), text.rstrip('\n'))

    def test_never_still_reports_missing_key(self):
        path = Path(__file__).resolve().parents[1] / 'examples' / 'orders.csv'
        status, report = self.run_example(str(path), '--key', 'missing',
                                          '--fail-on', 'never')
        self.assertEqual(status, 0)
        self.assertIn('key_missing', report)
