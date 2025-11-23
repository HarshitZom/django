"""
Tests for regex special characters in formset prefix.
Regression test for the bug where formset prefixes containing regex special
characters could cause data loss in admin changeform view.
"""
from django.contrib import admin
from django.contrib.auth.models import User
from django.test import RequestFactory, TestCase, override_settings

from .models import Band


class RegexPrefixBandAdmin(admin.ModelAdmin):
    """ModelAdmin with list_editable for testing."""
    list_display = ['name', 'nr_of_members']
    list_editable = ['nr_of_members']


site = admin.AdminSite(name='test_admin')
site.register(Band, RegexPrefixBandAdmin)


@override_settings(ROOT_URLCONF='admin_changelist.urls')
class RegexSpecialCharsPrefixTests(TestCase):
    """
    Test that formset prefixes containing regex special characters are
    properly escaped when used in regex patterns.
    """

    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(
            username='super',
            email='a@b.com',
            password='xxx'
        )
        cls.band = Band.objects.create(name='Test Band', nr_of_members=4)

    def setUp(self):
        self.factory = RequestFactory()

    def test_prefix_with_regex_special_chars(self):
        """
        Test that prefixes with regex special characters (like ., [, ], etc.)
        are properly escaped when building the pk_pattern regex.
        """
        model_admin = RegexPrefixBandAdmin(Band, site)

        # Test various prefixes containing regex special characters
        # These characters have special meaning in regex and must be escaped
        special_prefixes = [
            'form.',  # dot is a regex wildcard
            'form[0]',  # brackets are character classes
            'form(1)',  # parentheses are groups
            'form+',  # plus is one or more
            'form*',  # asterisk is zero or more
            'form?',  # question mark is optional
            'form|alt',  # pipe is alternation
            'form$',  # dollar is end anchor
            'form^',  # caret is start anchor
            'form\\test',  # backslash is escape
        ]

        for prefix in special_prefixes:
            with self.subTest(prefix=prefix):
                # Create a mock POST request with data that looks like a formset
                # The key format is: {prefix}-{index}-{field_name}
                post_data = {
                    f'{prefix}-0-id': str(self.band.pk),
                    f'{prefix}-0-nr_of_members': '5',
                    f'{prefix}-TOTAL_FORMS': '1',
                    f'{prefix}-INITIAL_FORMS': '1',
                }

                request = self.factory.post('/admin/admin_changelist/band/', post_data)
                request.user = self.superuser

                # This should not raise an exception even with special chars in prefix
                # The method should properly extract the PKs
                pks = model_admin._get_edited_object_pks(request, prefix)

                # Verify that the PK was correctly extracted
                self.assertEqual(len(pks), 1, f"Failed to extract PK with prefix: {prefix}")
                self.assertEqual(pks[0], str(self.band.pk),
                               f"Incorrect PK extracted with prefix: {prefix}")

    def test_prefix_without_special_chars_still_works(self):
        """
        Ensure that normal prefixes (without special characters) still work
        correctly after the fix.
        """
        model_admin = RegexPrefixBandAdmin(Band, site)

        # Normal prefixes that should work both before and after the fix
        normal_prefixes = ['form', 'inline', 'formset', 'my_prefix']

        for prefix in normal_prefixes:
            with self.subTest(prefix=prefix):
                post_data = {
                    f'{prefix}-0-id': str(self.band.pk),
                    f'{prefix}-0-nr_of_members': '5',
                    f'{prefix}-TOTAL_FORMS': '1',
                    f'{prefix}-INITIAL_FORMS': '1',
                }

                request = self.factory.post('/admin/admin_changelist/band/', post_data)
                request.user = self.superuser

                pks = model_admin._get_edited_object_pks(request, prefix)

                self.assertEqual(len(pks), 1, f"Failed to extract PK with prefix: {prefix}")
                self.assertEqual(pks[0], str(self.band.pk),
                               f"Incorrect PK extracted with prefix: {prefix}")

    def test_prefix_pattern_only_matches_correct_keys(self):
        """
        Test that the regex pattern correctly matches only the intended keys
        and doesn't match incorrect ones.
        """
        model_admin = RegexPrefixBandAdmin(Band, site)
        prefix = 'form'

        # Create POST data with various keys
        post_data = {
            f'{prefix}-0-id': str(self.band.pk),  # Should match
            f'{prefix}-0-name': 'Test',  # Should not match (wrong field)
            f'{prefix}-1-id': '999',  # Should match
            f'{prefix}x-0-id': '888',  # Should not match (prefix + extra char)
            f'x{prefix}-0-id': '777',  # Should not match (extra char + prefix)
            f'{prefix}-abc-id': '666',  # Should not match (non-digit index)
            'other-0-id': '555',  # Should not match (different prefix)
        }

        request = self.factory.post('/admin/admin_changelist/band/', post_data)
        request.user = self.superuser

        pks = model_admin._get_edited_object_pks(request, prefix)

        # Should only match form-0-id and form-1-id
        self.assertEqual(len(pks), 2)
        self.assertIn(str(self.band.pk), pks)
        self.assertIn('999', pks)
        # These should NOT be in the results
        self.assertNotIn('888', pks)
        self.assertNotIn('777', pks)
        self.assertNotIn('666', pks)
        self.assertNotIn('555', pks)
