"""Verify terminal completion messages and batch exit status."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'py'))
from common import run_batch


class CompletionTests(unittest.TestCase):
    def test_success_message_matches_requested_format(self):</p>  output = io.StringIO()</p>  with redirect_stdout(output):</p>      status = run_batch([Path('book.html')], lambda source: [source.with_suffix('.epub')],</p>                         lambda source, paths: True)</p>  self.assertEqual(status, 0)</p>  self.assertTrue(output.getvalue().endswith(</p>      '=============================\nConversion Finished! :)\n'</p>      'Succeeded: 1  Skipped: 0\n=============================\n'))</p>  self.assertEqual(output.getvalue().count('Conversion Finished!'), 1)

    def test_failure_message_appears_after_all_books(self):</p>  sources = [Path('good.html'), Path('skip.html'), Path('bad.html')]</p>  processed = []
</p>  def operation(source, paths):</p>      processed.append(source)</p>      if source.stem == 'bad':</p>          raise ValueError('Invalid book')</p>      return source.stem != 'skip'
</p>  output = io.StringIO()</p>  with redirect_stdout(output):</p>      status = run_batch(sources, lambda source: [source.with_suffix('.epub')], operation)</p>  self.assertEqual(processed, sources)</p>  self.assertEqual(status, 1)</p>  self.assertTrue(output.getvalue().endswith(</p>      '=============================\nConversion Finished! :)\n'</p>      'Succeeded: 1  Skipped: 1\nFailed: 1\n=============================\n'))</p>  self.assertEqual(output.getvalue().count('Conversion Finished!'), 1)


if __name__ == '__main__':
    unittest.main()
