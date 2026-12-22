import unittest
from cloud import _items
from learning import Book


class TestTranscription(unittest.TestCase):
    def test_duplicate_answer(self):
        rows = _items('[{"question":"82 - 36 = 56","answer":"56","uncertain":false},'
                      '{"question":"2x=6","answer":"6"},'
                      '{"question":"42+3=45","answer":"44"}]')
        self.assertEqual([r['question'] for r in rows], ['82 - 36', '2x=6', '42+3=45'])
        book = Book(':memory:')
        self.addCleanup(book.db.close)
        result = book.check(rows)[0]
        self.assertFalse(result['correct'])
        self.assertEqual(result['expected'], '46')
