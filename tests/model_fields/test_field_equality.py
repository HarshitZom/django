"""
Tests for Field equality, hashing, and ordering.
This specifically tests the issue where fields inherited from abstract models
should not be considered equal across different concrete models.
"""
from django.db import models
from django.test import SimpleTestCase


class FieldEqualityTests(SimpleTestCase):
    """Tests for Field.__eq__, __hash__, and __lt__ with abstract models."""

    def test_abstract_model_field_equality(self):
        """
        Fields inherited from abstract models should not be equal across
        different concrete models, even though they have the same creation_counter.
        """
        class AbstractModel(models.Model):
            myfield = models.IntegerField()

            class Meta:
                abstract = True

        class ConcreteModelB(AbstractModel):
            pass

        class ConcreteModelC(AbstractModel):
            pass

        field_b = ConcreteModelB._meta.get_field('myfield')
        field_c = ConcreteModelC._meta.get_field('myfield')

        # Fields from different models should not be equal
        self.assertNotEqual(field_b, field_c)
        self.assertFalse(field_b == field_c)

    def test_abstract_model_field_hash(self):
        """
        Fields inherited from abstract models should have different hashes
        when they belong to different concrete models.
        """
        class AbstractModel2(models.Model):
            myfield = models.IntegerField()

            class Meta:
                abstract = True

        class ConcreteModelD(AbstractModel2):
            pass

        class ConcreteModelE(AbstractModel2):
            pass

        field_d = ConcreteModelD._meta.get_field('myfield')
        field_e = ConcreteModelE._meta.get_field('myfield')

        # Fields from different models should have different hashes
        self.assertNotEqual(hash(field_d), hash(field_e))

    def test_abstract_model_field_set_uniqueness(self):
        """
        When adding fields from different models to a set, they should not
        be deduplicated even if they have the same creation_counter.
        This was the original bug report.
        """
        class AbstractModel3(models.Model):
            myfield = models.IntegerField()

            class Meta:
                abstract = True

        class ConcreteModelF(AbstractModel3):
            pass

        class ConcreteModelG(AbstractModel3):
            pass

        field_f = ConcreteModelF._meta.get_field('myfield')
        field_g = ConcreteModelG._meta.get_field('myfield')

        # Both fields should be present in the set
        field_set = {field_f, field_g}
        self.assertEqual(len(field_set), 2)
        self.assertIn(field_f, field_set)
        self.assertIn(field_g, field_set)

    def test_same_model_field_equality(self):
        """
        Fields from the same model should still be equal if they have
        the same creation_counter (though this is unlikely in practice).
        """
        class MyModel(models.Model):
            field1 = models.IntegerField()

            class Meta:
                app_label = 'test_app'

        field = MyModel._meta.get_field('field1')
        # Getting the same field twice should return equal objects
        field_again = MyModel._meta.get_field('field1')
        self.assertEqual(field, field_again)
        self.assertEqual(hash(field), hash(field_again))

    def test_field_ordering_by_creation_counter(self):
        """
        Fields should still be ordered by creation_counter first.
        """
        field1 = models.IntegerField()
        field2 = models.CharField(max_length=100)
        field3 = models.BooleanField()

        # These fields should be ordered by creation_counter
        self.assertLess(field1, field2)
        self.assertLess(field2, field3)
        self.assertLess(field1, field3)

    def test_field_ordering_with_same_creation_counter_different_models(self):
        """
        When fields have the same creation_counter but different models,
        they should be ordered by model name for consistency.
        """
        class AbstractModel(models.Model):
            myfield = models.IntegerField()

            class Meta:
                abstract = True

        class ModelA(AbstractModel):
            class Meta:
                app_label = 'app1'

        class ModelB(AbstractModel):
            class Meta:
                app_label = 'app1'

        field_a = ModelA._meta.get_field('myfield')
        field_b = ModelB._meta.get_field('myfield')

        # They should have the same creation_counter
        self.assertEqual(field_a.creation_counter, field_b.creation_counter)

        # But they should still be orderable (one should be less than the other)
        # The actual order doesn't matter, just that they're consistently ordered
        is_ordered = (field_a < field_b) or (field_b < field_a)
        self.assertTrue(is_ordered)

        # And they should maintain consistency
        if field_a < field_b:
            self.assertFalse(field_b < field_a)
        else:
            self.assertFalse(field_a < field_b)

    def test_field_without_model_equality(self):
        """
        Fields that haven't been attached to a model yet should compare
        based on creation_counter alone.
        """
        field1 = models.IntegerField()
        field2 = models.IntegerField()

        # Different creation_counters
        self.assertNotEqual(field1, field2)

        # Same field should equal itself
        self.assertEqual(field1, field1)
        self.assertEqual(hash(field1), hash(field1))

    def test_field_comparison_with_none(self):
        """
        Fields should handle comparison with None and other types gracefully.
        """
        field = models.IntegerField()

        self.assertNotEqual(field, None)
        self.assertNotEqual(field, 1)
        self.assertNotEqual(field, "string")

        # These should return NotImplemented, not raise
        self.assertIsNotNone(field)
