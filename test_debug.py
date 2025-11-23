"""Debug test to see what's happening"""
import datetime
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')
django.setup()

from django import forms
from tests.model_forms.models import PublicationDefaults


class CustomPublicationForm(forms.ModelForm):
    class Meta:
        model = PublicationDefaults
        fields = ['title']  # date_published is not in the form

    def clean(self):
        cleaned_data = super().clean()
        print(f"Before: cleaned_data = {cleaned_data}")
        # Set a custom date that should overwrite the default
        cleaned_data['date_published'] = datetime.date(2025, 6, 15)
        print(f"After: cleaned_data = {cleaned_data}")
        return cleaned_data


# Create and validate form
form = CustomPublicationForm(data={'title': 'Test Publication'})
print(f"Form is valid: {form.is_valid()}")
print(f"Form cleaned_data: {form.cleaned_data}")

# Check instance before save
print(f"Instance before save: date_published = {form.instance.date_published}")

# Save
instance = form.save()

# Check instance after save
print(f"Instance after save: date_published = {instance.date_published}")
print(f"Expected: {datetime.date(2025, 6, 15)}")
