from django.db import connection
from django.db.models import Max
from django.test import TestCase, skipUnlessDBFeature

from .models import AutoModel, Cash, CashModel, MyIntWrapper


class FromDBValueTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        CashModel.objects.create(cash='12.50')

    def test_simple_load(self):
        instance = CashModel.objects.get()
        self.assertIsInstance(instance.cash, Cash)

    def test_values_list(self):
        values_list = CashModel.objects.values_list('cash', flat=True)
        self.assertIsInstance(values_list[0], Cash)

    def test_values(self):
        values = CashModel.objects.values('cash')
        self.assertIsInstance(values[0]['cash'], Cash)

    def test_aggregation(self):
        maximum = CashModel.objects.aggregate(m=Max('cash'))['m']
        self.assertIsInstance(maximum, Cash)

    def test_defer(self):
        instance = CashModel.objects.defer('cash').get()
        self.assertIsInstance(instance.cash, Cash)

    def test_connection(self):
        instance = CashModel.objects.get()
        self.assertEqual(instance.cash.vendor, connection.vendor)


class FromDBValueInsertTest(TestCase):
    def test_autofield_from_db_value_on_insert(self):
        """Test that from_db_value is called for AutoField on insert."""
        am = AutoModel.objects.create()
        self.assertIsInstance(am.id, MyIntWrapper,
            "AutoField should use from_db_value converter on insert")

    @skipUnlessDBFeature('can_return_rows_from_bulk_insert')
    def test_autofield_from_db_value_on_bulk_create(self):
        """Test that from_db_value is called for AutoField on bulk_create."""
        ams = [AutoModel()]
        AutoModel.objects.bulk_create(ams)
        self.assertIsInstance(ams[0].id, MyIntWrapper,
            "AutoField should use from_db_value converter on bulk_create")

    def test_autofield_from_db_value_on_query(self):
        """Test that from_db_value is called for AutoField on query."""
        am = AutoModel.objects.create()
        am_queried = AutoModel.objects.first()
        self.assertIsInstance(am_queried.id, MyIntWrapper,
            "AutoField should use from_db_value converter on query")
