"""A stored reference is redirected only when it is the record's single one."""
import unittest
from stored_targets_set import redirect

LIVE, ABSENT = 'aaaaaaaa-0000-4000-8000-000000000001', 'aaaaaaaa-0000-4000-8000-000000000002'


class Redirect(unittest.TestCase):
    def test_only_the_target_changes(self):
        self.assertEqual(redirect('{2,' + LIVE + ',{2,1}}', LIVE, ABSENT), '{2,' + ABSENT + ',{2,1}}')

    def test_ambiguous_or_unusable_targets_are_refused(self):
        for plain, absent in (('{0}', ABSENT), ('{' + LIVE + ',' + LIVE + '}', ABSENT),
                              ('{' + LIVE + ',' + ABSENT + '}', ABSENT), ('{' + LIVE + '}', 'text')):
            with self.subTest(plain=plain), self.assertRaises(ValueError):
                redirect(plain, LIVE, absent)


if __name__ == '__main__':
    unittest.main()
