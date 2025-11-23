"""
Test for ManyToManyRel with through_fields being hashable.
Regression test for the bug where through_fields (a list) causes
TypeError: unhashable type: 'list' when checking proxy models.
"""
from django.db import models
from django.test import TestCase
from django.test.utils import isolate_apps


class ThroughFieldsHashableTests(TestCase):
    """
    Test that ManyToManyRel with through_fields can be hashed properly.
    This is particularly important for proxy model checks.
    """

    @isolate_apps('model_fields')
    def test_many_to_many_with_through_fields_and_proxy_model(self):
        """
        Test that a ManyToManyField with through_fields doesn't cause
        a TypeError when checking proxy models.

        This was failing because through_fields is a list, and lists are
        not hashable. The identity property of ManyToManyRel needs to
        call make_hashable on through_fields.
        """
        class Parent(models.Model):
            name = models.CharField(max_length=256)

            class Meta:
                app_label = 'model_fields'

        class ProxyParent(Parent):
            class Meta:
                proxy = True
                app_label = 'model_fields'

        class Child(models.Model):
            parent = models.ForeignKey(Parent, on_delete=models.CASCADE)
            many_to_many_field = models.ManyToManyField(
                to=Parent,
                through="ManyToManyModel",
                through_fields=['child', 'parent'],
                related_name="something"
            )

            class Meta:
                app_label = 'model_fields'

        class ManyToManyModel(models.Model):
            parent = models.ForeignKey(Parent, on_delete=models.CASCADE, related_name='+')
            child = models.ForeignKey(Child, on_delete=models.CASCADE, related_name='+')
            second_child = models.ForeignKey(
                Child, on_delete=models.CASCADE, null=True, default=None
            )

            class Meta:
                app_label = 'model_fields'

        # This should not raise TypeError: unhashable type: 'list'
        # The check method internally compares fields using hashing
        errors = ProxyParent.check()
        self.assertEqual(errors, [])

    @isolate_apps('model_fields')
    def test_many_to_many_rel_identity_is_hashable(self):
        """
        Test that ManyToManyRel.identity property returns a hashable tuple
        even when through_fields is provided as a list.
        """
        class Model1(models.Model):
            class Meta:
                app_label = 'model_fields'

        class Model2(models.Model):
            class Meta:
                app_label = 'model_fields'

        class Through(models.Model):
            model1 = models.ForeignKey(Model1, on_delete=models.CASCADE)
            model2 = models.ForeignKey(Model2, on_delete=models.CASCADE)

            class Meta:
                app_label = 'model_fields'

        class MyModel(models.Model):
            m2m = models.ManyToManyField(
                Model2,
                through=Through,
                through_fields=['model1', 'model2']
            )

            class Meta:
                app_label = 'model_fields'

        # Get the ManyToManyRel object
        field = MyModel._meta.get_field('m2m')
        rel = field.remote_field

        # This should not raise TypeError: unhashable type: 'list'
        identity = rel.identity
        hash_value = hash(identity)

        # Verify it's actually hashable
        self.assertIsInstance(hash_value, int)

        # Verify we can use it in a set (which requires hashability)
        rel_set = {rel}
        self.assertEqual(len(rel_set), 1)
