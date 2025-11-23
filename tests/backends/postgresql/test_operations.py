import unittest

import pytz

try:
    import zoneinfo
except ImportError:
    try:
        from backports import zoneinfo
    except ImportError:
        zoneinfo = None

from django.core.management.color import no_style
from django.db import connection
from django.test import SimpleTestCase

from ..models import Person, Tag


@unittest.skipUnless(connection.vendor == 'postgresql', 'PostgreSQL tests.')
class PostgreSQLOperationsTests(SimpleTestCase):
    def test_sql_flush(self):
        self.assertEqual(
            connection.ops.sql_flush(
                no_style(),
                [Person._meta.db_table, Tag._meta.db_table],
            ),
            ['TRUNCATE "backends_person", "backends_tag";'],
        )

    def test_sql_flush_allow_cascade(self):
        self.assertEqual(
            connection.ops.sql_flush(
                no_style(),
                [Person._meta.db_table, Tag._meta.db_table],
                allow_cascade=True,
            ),
            ['TRUNCATE "backends_person", "backends_tag" CASCADE;'],
        )

    def test_sql_flush_sequences(self):
        self.assertEqual(
            connection.ops.sql_flush(
                no_style(),
                [Person._meta.db_table, Tag._meta.db_table],
                reset_sequences=True,
            ),
            ['TRUNCATE "backends_person", "backends_tag" RESTART IDENTITY;'],
        )

    def test_sql_flush_sequences_allow_cascade(self):
        self.assertEqual(
            connection.ops.sql_flush(
                no_style(),
                [Person._meta.db_table, Tag._meta.db_table],
                reset_sequences=True,
                allow_cascade=True,
            ),
            ['TRUNCATE "backends_person", "backends_tag" RESTART IDENTITY CASCADE;'],
        )

    def test_prepare_tzname_delta_with_offset_strings(self):
        """
        _prepare_tzname_delta should reverse signs for offset strings
        like '+10' or '-05:30'.
        """
        ops = connection.ops
        # Positive offset becomes negative
        self.assertEqual(ops._prepare_tzname_delta('+10'), '-10')
        self.assertEqual(ops._prepare_tzname_delta('+05:30'), '-05:30')
        # Negative offset becomes positive
        self.assertEqual(ops._prepare_tzname_delta('-10'), '+10')
        self.assertEqual(ops._prepare_tzname_delta('-05:30'), '+05:30')

    def test_prepare_tzname_delta_with_named_timezones(self):
        """
        _prepare_tzname_delta should NOT modify named timezones,
        including Etc/GMT timezones which contain +/- in their name.
        """
        ops = connection.ops
        # Named timezones should pass through unchanged
        self.assertEqual(ops._prepare_tzname_delta('America/New_York'), 'America/New_York')
        self.assertEqual(ops._prepare_tzname_delta('Europe/London'), 'Europe/London')
        self.assertEqual(ops._prepare_tzname_delta('Australia/Melbourne'), 'Australia/Melbourne')
        # Etc/GMT timezones should also pass through unchanged
        # Note: Etc/GMT-10 means UTC+10 (confusing naming convention)
        self.assertEqual(ops._prepare_tzname_delta('Etc/GMT-10'), 'Etc/GMT-10')
        self.assertEqual(ops._prepare_tzname_delta('Etc/GMT+5'), 'Etc/GMT+5')
        self.assertEqual(ops._prepare_tzname_delta('Etc/GMT-3'), 'Etc/GMT-3')

    def test_prepare_tzname_delta_with_utc(self):
        """
        _prepare_tzname_delta should handle UTC-related timezone names.
        """
        ops = connection.ops
        self.assertEqual(ops._prepare_tzname_delta('UTC'), 'UTC')
        self.assertEqual(ops._prepare_tzname_delta('GMT'), 'GMT')
