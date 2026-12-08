"""Verify terminal completion messages and batch exit status."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'py'))
from common import run_batch


class CompletionTests(unittest.TestCase):
    def test_success_message_matches_requested_format(self):
        output = io.StringIO()
        with redirect_stdout(output):
            status = run_batch([Path('book.html')], lambda source: [source.with_suffix('.epub')],
                               lambda source, paths: True)
        self.assertEqual(status, 0)
        self.assertTrue(output.getvalue().endswith(
            '=============================\nConversion Finished! :)\n'
            'Succeeded: 1  Skipped: 0\n=============================\n'))
        self.assertEqual(output.getvalue().count('Conversion Finished!'), 1)

    def test_failure_message_appears_after_all_books(self):
        sources = [Path('good.html'), Path('skip.html'), Path('bad.html')]
        processed = []

        def operation(source, paths):
            processed.append(source)
            if source.stem == 'bad':
                raise ValueError('Invalid book')
            return source.stem != 'skip'

        output = io.StringIO()
        with redirect_stdout(output):
            status = run_batch(sources, lambda source: [source.with_suffix('.epub')], operation)
        self.assertEqual(processed, sources)
        self.assertEqual(status, 1)
        self.assertTrue(output.getvalue().endswith(
            '=============================\nConversion Finished! :)\n'
            'Succeeded: 1  Skipped: 1\nFailed: 1\n=============================\n'))
        self.assertEqual(output.getvalue().count('Conversion Finished!'), 1)


if __name__ == '__main__':
    unittest.main()
