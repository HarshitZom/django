"""
Test for deferred fields bug when following prefetches back to the parent object.
"""

from django.db.models import Prefetch
from django.test import TestCase

from .models import Company, User, UserProfile


class PrefetchDeferredFieldsTests(TestCase):
    def test_only_related_queryset_one_to_one(self):
        """
        Test that deferred fields are correctly handled when following
        prefetches back to the "parent" object with OneToOneField.
        """
        user = User.objects.create(
            email="test@example.com",
            kind="ADMIN",
        )
        UserProfile.objects.create(user=user, full_name="Test Tester")
        queryset = User.objects.only("email").prefetch_related(
            Prefetch(
                "userprofile",
                queryset=UserProfile.objects.prefetch_related(
                    Prefetch("user", queryset=User.objects.only("kind"))
                ),
            )
        )
        with self.assertNumQueries(3):
            user = queryset.first()
        with self.assertNumQueries(0):
            self.assertEqual(user.userprofile.user.kind, "ADMIN")

    def test_only_related_queryset_foreign_key(self):
        """
        Test that deferred fields are correctly handled when following
        prefetches back to the "parent" object with ForeignKey.
        """
        user = User.objects.create(
            email="test@example.com",
            kind="ADMIN",
        )
        Company.objects.create(owner=user, name="Test Company")
        queryset = User.objects.only("email").prefetch_related(
            Prefetch(
                "companies",
                queryset=Company.objects.prefetch_related(
                    Prefetch("owner", queryset=User.objects.only("kind"))
                ),
            )
        )
        with self.assertNumQueries(3):
            user = queryset.first()
        with self.assertNumQueries(0):
            company = user.companies.all()[0]
            self.assertEqual(company.owner.kind, "ADMIN")

    def test_only_related_queryset_reverse_one_to_one(self):
        """
        Test that deferred fields are correctly handled when prefetching
        from the reverse side of a OneToOneField.
        """
        user = User.objects.create(
            email="test@example.com",
            kind="ADMIN",
        )
        UserProfile.objects.create(user=user, full_name="Test Tester")
        # Need to include user_id in the only() to avoid extra query for the FK
        queryset = UserProfile.objects.only("full_name", "user").prefetch_related(
            Prefetch("user", queryset=User.objects.only("kind"))
        )
        with self.assertNumQueries(2):
            profile = queryset.first()
        with self.assertNumQueries(0):
            self.assertEqual(profile.user.kind, "ADMIN")

    def test_get_deferred_fields_with_nested_prefetch(self):
        """
        Regression test for #XXXXX.
        When following prefetches back to the "parent" object, the deferred
        fields should be correctly reported based on the queryset used for
        the prefetch, not inherited from the outer queryset.
        """
        user = User.objects.create(
            email="test@example.com",
            kind="ADMIN",
        )
        UserProfile.objects.create(user=user, full_name="Test Tester")
        queryset = User.objects.only("email").prefetch_related(
            Prefetch(
                "userprofile",
                queryset=UserProfile.objects.prefetch_related(
                    Prefetch("user", queryset=User.objects.only("kind"))
                ),
            )
        )
        user = queryset.first()
        # The outer user should have kind deferred
        self.assertIn('kind', user.get_deferred_fields())
        self.assertNotIn('email', user.get_deferred_fields())
        # The nested user should have email deferred, not kind
        nested_user = user.userprofile.user
        self.assertNotIn('kind', nested_user.get_deferred_fields())
        self.assertIn('email', nested_user.get_deferred_fields())
