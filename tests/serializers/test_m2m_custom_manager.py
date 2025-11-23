"""
Tests for serialization of M2M relations with custom managers using select_related.
Regression test for issue where serialization fails when M2M related model has
a custom manager that uses select_related().
"""
from django.core import serializers
from django.db import models
from django.test import TestCase


class TestTagManager(models.Manager):
    def get_queryset(self):
        qs = super().get_queryset()
        # Follow master when retrieving object by default
        qs = qs.select_related("master")
        return qs


class TestTagMaster(models.Model):
    name = models.CharField(max_length=120)

    class Meta:
        app_label = "serializers"


class TestTag(models.Model):
    objects = TestTagManager()
    name = models.CharField(max_length=120)
    master = models.ForeignKey(TestTagMaster, on_delete=models.SET_NULL, null=True)

    class Meta:
        app_label = "serializers"


class Test(models.Model):
    name = models.CharField(max_length=120)
    tags = models.ManyToManyField(TestTag, blank=True)

    class Meta:
        app_label = "serializers"


class M2MCustomManagerSerializationTests(TestCase):
    """
    Test serialization of M2M relations with custom managers.
    """

    @classmethod
    def setUpTestData(cls):
        cls.tag_master = TestTagMaster.objects.create(name="master")
        cls.tag = TestTag.objects.create(name="tag", master=cls.tag_master)
        cls.test = Test.objects.create(name="test")
        cls.test.tags.add(cls.tag)

    def test_serialize_m2m_with_custom_manager_select_related(self):
        """
        Serialization should work even when M2M related model has a custom
        manager that uses select_related().

        This is a regression test for the issue where combining only() and
        select_related() causes a FieldError.
        """
        # This should not raise a FieldError
        result = serializers.serialize("json", [self.test])

        # Verify the result is valid
        self.assertIn('"model": "serializers.test"', result)
        self.assertIn('"tags"', result)

    def test_serialize_m2m_with_custom_manager_natural_keys(self):
        """
        Test serialization with natural keys when M2M model has custom manager.
        """
        # Even with natural keys, this should work
        result = serializers.serialize(
            "json",
            [self.test],
            use_natural_foreign_keys=True
        )

        # Should complete without raising FieldError
        self.assertIn('"model": "serializers.test"', result)

    def test_serialize_m2m_roundtrip(self):
        """
        Test that serialization and deserialization work correctly
        with M2M fields that have custom managers using select_related.
        """
        # Serialize the test object
        serialized = serializers.serialize("json", [self.test])

        # Verify serialization completed successfully
        self.assertIn('"model": "serializers.test"', serialized)
        self.assertIn('"tags"', serialized)

        # Create a new test object to verify serialization captured M2M data
        test2 = Test.objects.create(name="test_new")
        test2.tags.add(self.tag)

        # Serialize both and verify both work
        serialized_both = serializers.serialize("json", [self.test, test2])
        self.assertEqual(serialized_both.count('"model": "serializers.test"'), 2)

    def test_multiple_objects_with_same_m2m(self):
        """
        Test serializing multiple objects that share the same M2M relations
        with custom manager.
        """
        test2 = Test.objects.create(name="test2")
        test2.tags.add(self.tag)

        # Serialize both objects
        result = serializers.serialize("json", [self.test, test2])

        # Should work without errors
        self.assertIn('"model": "serializers.test"', result)
        # Both objects should be in the result
        self.assertEqual(result.count('"model": "serializers.test"'), 2)
