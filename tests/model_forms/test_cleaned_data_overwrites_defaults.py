"""
Test that cleaned_data can overwrite fields with default values.
"""
import datetime
from django import forms
from django.test import TestCase
from .models import PublicationDefaults


class CleanedDataOverwritesDefaultsTestCase(TestCase):
    """
    Test that values in cleaned_data can overwrite model fields' default values,
    even when the field is not present in the POST data.
    """

    def test_cleaned_data_overwrites_date_default(self):
        """
        Test that a date field with a default can be overwritten via cleaned_data.
        """
        class CustomPublicationForm(forms.ModelForm):
            class Meta:
                model = PublicationDefaults
                fields = ['title']  # date_published is not in the form

            def clean(self):
                cleaned_data = super().clean()
                # Set a custom date that should overwrite the default
                cleaned_data['date_published'] = datetime.date(2025, 6, 15)
                return cleaned_data

        form = CustomPublicationForm(data={'title': 'Test Publication'})
        self.assertTrue(form.is_valid())
        instance = form.save()

        # The cleaned_data value should have been used, not the default
        self.assertEqual(instance.date_published, datetime.date(2025, 6, 15))

    def test_cleaned_data_overwrites_datetime_default(self):
        """
        Test that a datetime field with a default can be overwritten via cleaned_data.
        """
        class CustomPublicationForm(forms.ModelForm):
            class Meta:
                model = PublicationDefaults
                fields = ['title']  # datetime_published is not in the form

            def clean(self):
                cleaned_data = super().clean()
                # Set a custom datetime that should overwrite the default
                cleaned_data['datetime_published'] = datetime.datetime(2025, 11, 23, 10, 30)
                return cleaned_data

        form = CustomPublicationForm(data={'title': 'Test Publication'})
        self.assertTrue(form.is_valid())
        instance = form.save()

        # The cleaned_data value should have been used, not the default
        self.assertEqual(instance.datetime_published, datetime.datetime(2025, 11, 23, 10, 30))

    def test_cleaned_data_overwrites_choice_default(self):
        """
        Test that a choice field with a default can be overwritten via cleaned_data.
        """
        class CustomPublicationForm(forms.ModelForm):
            class Meta:
                model = PublicationDefaults
                fields = ['title']  # mode is not in the form

            def clean(self):
                cleaned_data = super().clean()
                # Set a mode value that should overwrite the default
                cleaned_data['mode'] = 'de'
                return cleaned_data

        form = CustomPublicationForm(data={'title': 'Test Publication'})
        self.assertTrue(form.is_valid())
        instance = form.save()

        # The cleaned_data value should have been used, not the default
        self.assertEqual(instance.mode, 'de')

    def test_cleaned_data_overwrites_integer_choice_default(self):
        """
        Test that an integer choice field with a default can be overwritten via cleaned_data.
        """
        class CustomPublicationForm(forms.ModelForm):
            class Meta:
                model = PublicationDefaults
                fields = ['title']  # category is not in the form

            def clean(self):
                cleaned_data = super().clean()
                # Set a category value that should overwrite the default
                cleaned_data['category'] = 2
                return cleaned_data

        form = CustomPublicationForm(data={'title': 'Test Publication'})
        self.assertTrue(form.is_valid())
        instance = form.save()

        # The cleaned_data value should have been used, not the default
        self.assertEqual(instance.category, 2)

    def test_cleaned_data_overwrites_boolean_default(self):
        """
        Test that a boolean field with a default can be overwritten via cleaned_data.
        """
        class CustomPublicationForm(forms.ModelForm):
            class Meta:
                model = PublicationDefaults
                fields = ['title']  # active is not in the form

            def clean(self):
                cleaned_data = super().clean()
                # Set active to False (opposite of default True)
                cleaned_data['active'] = False
                return cleaned_data

        form = CustomPublicationForm(data={'title': 'Test Publication'})
        self.assertTrue(form.is_valid())
        instance = form.save()

        # The cleaned_data value should have been used, not the default
        self.assertEqual(instance.active, False)

    def test_cleaned_data_derived_from_another_field(self):
        """
        Test a common use case: deriving one field's value from another field.
        This is the scenario described in the ticket.
        """
        class CustomPublicationForm(forms.ModelForm):
            class Meta:
                model = PublicationDefaults
                fields = ['title', 'date_published']

            def clean(self):
                cleaned_data = super().clean()
                # Automatically set datetime_published based on date_published
                if 'date_published' in cleaned_data:
                    date_pub = cleaned_data['date_published']
                    cleaned_data['datetime_published'] = datetime.datetime.combine(
                        date_pub, datetime.time(12, 0)
                    )
                return cleaned_data

        form = CustomPublicationForm(data={
            'title': 'Test Publication',
            'date_published': '2025-12-25'
        })
        self.assertTrue(form.is_valid())
        instance = form.save()

        # datetime_published should be derived from date_published, not use the default
        self.assertEqual(instance.date_published, datetime.date(2025, 12, 25))
        self.assertEqual(instance.datetime_published, datetime.datetime(2025, 12, 25, 12, 0))

    def test_field_in_form_still_works(self):
        """
        Test that fields that ARE in the form continue to work normally.
        """
        class NormalPublicationForm(forms.ModelForm):
            class Meta:
                model = PublicationDefaults
                fields = ['title', 'date_published', 'mode']

        form = NormalPublicationForm(data={
            'title': 'Test Publication',
            'date_published': '2025-12-25',
            'mode': 'de'
        })
        self.assertTrue(form.is_valid())
        instance = form.save()

        self.assertEqual(instance.title, 'Test Publication')
        self.assertEqual(instance.date_published, datetime.date(2025, 12, 25))
        self.assertEqual(instance.mode, 'de')
        # category should still have the default since it's not in the form or cleaned_data
        self.assertEqual(instance.category, 3)
