"""
Tests to verify SQL generation for count queries with annotations.
"""
from django.db.models import Count
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.db import connection

from .models import Tag, Note


class CountAnnotationSQLTests(TestCase):
    """Test the SQL generated for count queries with annotations."""

    @classmethod
    def setUpTestData(cls):
        cls.tag1 = Tag.objects.create(name="tag1")
        cls.tag2 = Tag.objects.create(name="tag2")
        cls.note1 = Note.objects.create(note="note1", misc="misc1", tag=cls.tag1)

    def test_count_without_annotation_sql(self):
        """Baseline: count without annotation."""
        qs = Tag.objects.all()
        with CaptureQueriesContext(connection) as ctx:
            count = qs.count()

        sql = ctx.captured_queries[0]['sql']
        self.assertEqual(count, 2)
        # Simple count should not have joins
        self.assertNotIn('JOIN', sql.upper())

    def test_count_with_unused_annotation_sql(self):
        """
        Count with unused annotation should not include the annotation in SQL.
        This is the main optimization being tested.
        """
        qs = Tag.objects.annotate(note_count=Count('note'))
        with CaptureQueriesContext(connection) as ctx:
            count = qs.count()

        sql = ctx.captured_queries[0]['sql']
        self.assertEqual(count, 2)

        # The optimization strips the unused annotation from the SELECT clause
        print(f"\n\nUNUSED ANNOTATION SQL:\n{sql}\n")

        # The annotation COUNT should not be in the subquery SELECT
        # (it was present before the optimization)
        self.assertNotIn('AS "note_count"', sql,
                         "Unused annotation should not be selected in count query")

    def test_count_with_used_annotation_sql(self):
        """
        Count with annotation used in filter should include the annotation.
        """
        qs = Tag.objects.annotate(note_count=Count('note')).filter(note_count__gt=0)
        with CaptureQueriesContext(connection) as ctx:
            count = qs.count()

        sql = ctx.captured_queries[0]['sql']
        print(f"\n\nUSED ANNOTATION SQL:\n{sql}\n")
        print(f"Count result: {count} (expected: 1)")

        # This should include a JOIN because the annotation is used
        self.assertIn('JOIN', sql.upper(),
                      "Used annotation must be present in count query")
        self.assertEqual(count, 1)  # Only tag1 has a note
