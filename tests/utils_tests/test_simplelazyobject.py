import pickle
import sqlite3

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils.functional import SimpleLazyObject


class TestUtilsSimpleLazyObjectDjangoTestCase(TestCase):

    def test_pickle(self):
        user = User.objects.create_user('johndoe', 'john@example.com', 'pass')
        x = SimpleLazyObject(lambda: user)
        pickle.dumps(x)
        # Try the variant protocol levels.
        pickle.dumps(x, 0)
        pickle.dumps(x, 1)
        pickle.dumps(x, 2)

    def test_sqlite3_adapt_protocol(self):
        """
        Test that SimpleLazyObject supports the sqlite3 adapter protocol
        via __conform__. This is needed to allow SimpleLazyObject-wrapped
        values to be used as SQLite query parameters.
        """
        # Create a SimpleLazyObject wrapping a string
        lazy_string = SimpleLazyObject(lambda: 'test-value')

        # Test that it can be used in SQLite queries
        conn = sqlite3.connect(':memory:')
        cursor = conn.cursor()
        cursor.execute('CREATE TABLE test (name TEXT)')
        # This should not raise "unsupported type" error
        cursor.execute('INSERT INTO test VALUES (?)', (lazy_string,))
        cursor.execute('SELECT * FROM test WHERE name = ?', (lazy_string,))
        result = cursor.fetchone()
        self.assertEqual(result[0], 'test-value')
        conn.close()

    def test_conform_returns_wrapped_value(self):
        """
        Test that __conform__ returns the wrapped value when it doesn't
        have its own __conform__ method.
        """
        lazy_string = SimpleLazyObject(lambda: 'test')
        # Call __conform__ with None as protocol (common usage)
        result = lazy_string.__conform__(None)
        self.assertEqual(result, 'test')
        self.assertIsInstance(result, str)

    def test_conform_delegates_to_wrapped(self):
        """
        Test that __conform__ delegates to the wrapped object's __conform__
        method if it has one.
        """
        class CustomObject:
            def __conform__(self, protocol):
                return 'custom-conform'

        lazy_custom = SimpleLazyObject(lambda: CustomObject())
        result = lazy_custom.__conform__(None)
        self.assertEqual(result, 'custom-conform')
