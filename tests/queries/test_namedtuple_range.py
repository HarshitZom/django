"""
Test for named tuple support in range lookups (issue in Django 3.0).

This test ensures that named tuples can be used as arguments to __range
queryset filters without causing a TypeError.
"""
from collections import namedtuple
from django.test import TestCase
from .models import Item, Author, ExtraInfo, Note, Tag


class NamedTupleRangeTest(TestCase):
    """
    Test that named tuples work as arguments to __range lookups.

    In Django 2.2, this worked fine. In Django 3.0, it caused:
    TypeError: __new__() missing 1 required positional argument: 'far'

    This happens because resolve_lookup_value tries to reconstruct tuples
    after resolving their elements, but named tuples require positional
    arguments, not an iterable.
    """

    @classmethod
    def setUpTestData(cls):
        # Create test data
        cls.extra1 = ExtraInfo.objects.create(info='extra1', value=5)
        cls.extra2 = ExtraInfo.objects.create(info='extra2', value=15)
        cls.extra3 = ExtraInfo.objects.create(info='extra3', value=25)

        cls.author1 = Author.objects.create(name='author1', num=1, extra=cls.extra1)
        cls.author2 = Author.objects.create(name='author2', num=2, extra=cls.extra2)
        cls.author3 = Author.objects.create(name='author3', num=3, extra=cls.extra3)

    def test_namedtuple_range_lookup(self):
        """Test that named tuples work with __range lookups."""
        # Define a named tuple
        Range = namedtuple('Range', ['near', 'far'])

        # Create a named tuple instance
        value_range = Range(1, 2)

        # This should not raise a TypeError
        result = Author.objects.filter(num__range=value_range)

        # Check that we get the expected results
        self.assertEqual(result.count(), 2)
        self.assertIn(self.author1, result)
        self.assertIn(self.author2, result)

    def test_regular_tuple_range_lookup(self):
        """Test that regular tuples still work with __range lookups."""
        # Regular tuple (this should continue to work)
        value_range = (1, 2)

        result = Author.objects.filter(num__range=value_range)

        # Check that we get the expected results
        self.assertEqual(result.count(), 2)
        self.assertIn(self.author1, result)
        self.assertIn(self.author2, result)

    def test_list_range_lookup(self):
        """Test that lists still work with __range lookups."""
        # List (this should continue to work)
        value_range = [1, 2]

        result = Author.objects.filter(num__range=value_range)

        # Check that we get the expected results
        self.assertEqual(result.count(), 2)
        self.assertIn(self.author1, result)
        self.assertIn(self.author2, result)

    def test_namedtuple_with_related_field_range(self):
        """Test named tuples work with __range on related fields."""
        Range = namedtuple('Range', ['low', 'high'])
        value_range = Range(1, 20)

        # Query using a related field
        result = Author.objects.filter(extra__value__range=value_range)

        # Should find authors with extra.value between 1 and 20
        self.assertEqual(result.count(), 2)
        self.assertIn(self.author1, result)
        self.assertIn(self.author2, result)
