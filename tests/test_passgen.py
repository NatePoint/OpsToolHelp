"""Тесты генератора паролей."""
import re
import unittest

from opspulse import passgen


class TestGenerate(unittest.TestCase):
    def test_length_and_count(self):
        passwords = passgen.generate(length=20, count=5)
        self.assertEqual(len(passwords), 5)
        for password in passwords:
            self.assertEqual(len(password), 20)

    def test_classes_present(self):
        passwords = passgen.generate(length=16, count=50)
        joined = "".join(passwords)
        self.assertTrue(any(ch.islower() for ch in joined))
        self.assertTrue(any(ch.isupper() for ch in joined))
        self.assertTrue(any(ch.isdigit() for ch in joined))
        self.assertTrue(any(ch in passgen.SYMBOLS for ch in joined))

    def test_no_ambiguous(self):
        for _ in range(20):
            password = passgen.generate(length=24, no_ambiguous=True)[0]
            for ch in password:
                self.assertNotIn(ch, passgen.AMBIGUOUS)

    def test_no_symbols(self):
        passwords = passgen.generate(length=16, count=20, symbols=False)
        joined = "".join(passwords)
        for ch in joined:
            self.assertNotIn(ch, passgen.SYMBOLS)

    def test_no_digits(self):
        passwords = passgen.generate(length=16, count=20, digits=False)
        joined = "".join(passwords)
        self.assertFalse(any(ch.isdigit() for ch in joined))

    def test_unique(self):
        passwords = passgen.generate(length=24, count=100)
        self.assertEqual(len(set(passwords)), 100)

    def test_pronounceable(self):
        passwords = passgen.generate(count=10, pronounceable=True)
        pattern = re.compile(r"^[А-Я][а-я]{7,}$")
        for password in passwords:
            self.assertRegex(password, pattern)

    def test_min_length_raises(self):
        with self.assertRaises(ValueError):
            passgen.generate(length=2)

    def test_bad_count_raises(self):
        with self.assertRaises(ValueError):
            passgen.generate(count=0)


if __name__ == "__main__":
    unittest.main()
