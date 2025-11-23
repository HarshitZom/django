"""
Tests for Field.__deepcopy__() method, ensuring proper deep copying of all attributes.
"""
import copy
from django.forms import CharField, Form
from django.test import SimpleTestCase


class FieldDeepCopyTest(SimpleTestCase):
    """Tests for the Field.__deepcopy__() method."""

    def test_field_deepcopy_error_messages_independence(self):
        """
        Test that __deepcopy__ creates independent error_messages dictionaries.
        Modifying one field's error_messages should not affect another field's.
        """
        # Create a field with custom error messages
        original_field = CharField(
            max_length=10,
            error_messages={'required': 'Original required message'}
        )

        # Deep copy the field
        copied_field = copy.deepcopy(original_field)

        # Verify the error_messages dictionaries are different objects
        self.assertIsNot(
            original_field.error_messages,
            copied_field.error_messages,
            "error_messages should be deep copied, not shared"
        )

        # Modify the copied field's error messages
        copied_field.error_messages['required'] = 'Modified required message'

        # Verify original field's error messages are unchanged
        self.assertEqual(
            original_field.error_messages['required'],
            'Original required message',
            "Original field's error_messages should not be affected by changes to the copy"
        )
        self.assertEqual(
            copied_field.error_messages['required'],
            'Modified required message',
            "Copied field's error_messages should reflect the modification"
        )

    def test_form_instances_have_independent_field_error_messages(self):
        """
        Test that multiple instances of the same Form have independent field error messages.
        This is the real-world scenario described in the bug report.
        """
        class ProfileForm(Form):
            name = CharField(max_length=10)

            def __init__(self, *args, **kwargs):
                custom_message = kwargs.pop('custom_message', None)
                super().__init__(*args, **kwargs)
                if custom_message:
                    self.fields['name'].error_messages['required'] = custom_message

        # Create two form instances with different custom messages
        form1 = ProfileForm(custom_message='Form 1 custom message')
        form2 = ProfileForm(custom_message='Form 2 custom message')

        # Verify that each form has its own error message
        self.assertEqual(
            form1.fields['name'].error_messages['required'],
            'Form 1 custom message'
        )
        self.assertEqual(
            form2.fields['name'].error_messages['required'],
            'Form 2 custom message'
        )

        # Modify form1's error message
        form1.fields['name'].error_messages['required'] = 'Modified form 1 message'

        # Verify form2's error message is unchanged
        self.assertEqual(
            form2.fields['name'].error_messages['required'],
            'Form 2 custom message',
            "Form 2's error messages should not be affected by changes to Form 1"
        )

    def test_field_deepcopy_preserves_error_messages(self):
        """
        Test that __deepcopy__ preserves all error messages from the original field.
        """
        original_field = CharField(
            max_length=10,
            min_length=3,
            error_messages={
                'required': 'Custom required',
                'max_length': 'Custom max_length',
                'min_length': 'Custom min_length',
            }
        )

        copied_field = copy.deepcopy(original_field)

        # Verify all error messages are preserved
        self.assertEqual(
            copied_field.error_messages['required'],
            'Custom required'
        )
        self.assertEqual(
            copied_field.error_messages['max_length'],
            'Custom max_length'
        )
        self.assertEqual(
            copied_field.error_messages['min_length'],
            'Custom min_length'
        )

    def test_nested_error_message_modifications_dont_affect_original(self):
        """
        Test that modifications to nested structures in error_messages don't affect the original.
        Note: Error messages are typically strings, but this tests the deep copy behavior.
        """
        # Create a field
        original_field = CharField(
            error_messages={'required': 'Original message'}
        )

        # Deep copy the field
        copied_field = copy.deepcopy(original_field)

        # Add a new error message to the copy
        copied_field.error_messages['custom'] = 'Custom error'

        # Verify the original doesn't have the new error message
        self.assertNotIn(
            'custom',
            original_field.error_messages,
            "Original field should not have the new error message added to the copy"
        )

        # Verify the copy has the new error message
        self.assertIn(
            'custom',
            copied_field.error_messages,
            "Copied field should have the new error message"
        )

    def test_base_field_error_messages_not_shared_across_form_classes(self):
        """
        Test that base_fields from different form classes don't share error messages.
        Regression test for the issue where modifying error_messages in one form
        class would affect other form classes using the same field type.
        """
        class FormA(Form):
            name = CharField()

        class FormB(Form):
            name = CharField()

        # Store original error message
        original_message = FormA.base_fields['name'].error_messages['required']

        # Modify FormA's base field error message
        FormA.base_fields['name'].error_messages['required'] = 'FormA custom message'

        # Verify FormB's base field is unaffected
        # Note: This test assumes base_fields are independent per class.
        # However, if they share class-level field definitions, this would fail.
        # The real issue is with form instances, tested in other tests.
        self.assertEqual(
            FormB.base_fields['name'].error_messages['required'],
            original_message,
            "FormB's base field should not be affected by changes to FormA's base field"
        )

        # Reset for other tests
        FormA.base_fields['name'].error_messages['required'] = original_message

    def test_form_subclass_error_message_customization(self):
        """
        Test that subclassing a form and customizing error messages works correctly.
        This is a common pattern in Django applications.
        """
        class BaseForm(Form):
            email = CharField()

        class CustomizedForm(BaseForm):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.fields['email'].error_messages['required'] = 'Email is required!'

        # Create instances
        base_form = BaseForm()
        custom_form = CustomizedForm()

        # Verify they have different error messages
        self.assertNotEqual(
            base_form.fields['email'].error_messages['required'],
            custom_form.fields['email'].error_messages['required']
        )

        # Verify custom form has the expected message
        self.assertEqual(
            custom_form.fields['email'].error_messages['required'],
            'Email is required!'
        )
