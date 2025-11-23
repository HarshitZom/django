from unittest import mock

from django.contrib.messages import constants
from django.contrib.messages.storage.base import Message
from django.test import SimpleTestCase, override_settings


class MessageTests(SimpleTestCase):
    def test_eq(self):
        msg_1 = Message(constants.INFO, 'Test message 1')
        msg_2 = Message(constants.INFO, 'Test message 2')
        msg_3 = Message(constants.WARNING, 'Test message 1')
        self.assertEqual(msg_1, msg_1)
        self.assertEqual(msg_1, mock.ANY)
        self.assertNotEqual(msg_1, msg_2)
        self.assertNotEqual(msg_1, msg_3)
        self.assertNotEqual(msg_2, msg_3)

    def test_level_tag_default(self):
        """Test that default level tags are correctly applied."""
        msg = Message(constants.INFO, 'Test message')
        self.assertEqual(msg.level_tag, 'info')

        msg = Message(constants.DEBUG, 'Debug message')
        self.assertEqual(msg.level_tag, 'debug')

        msg = Message(constants.WARNING, 'Warning message')
        self.assertEqual(msg.level_tag, 'warning')

        msg = Message(constants.ERROR, 'Error message')
        self.assertEqual(msg.level_tag, 'error')

        msg = Message(constants.SUCCESS, 'Success message')
        self.assertEqual(msg.level_tag, 'success')

    def test_level_tag_custom_level(self):
        """Test that custom level without tag returns empty string."""
        msg = Message(99, 'Custom level message')
        self.assertEqual(msg.level_tag, '')

    @override_settings(MESSAGE_TAGS={constants.INFO: 'information'})
    def test_level_tag_override_settings(self):
        """Test that @override_settings correctly updates MESSAGE_TAGS."""
        msg = Message(constants.INFO, 'Test message')
        self.assertEqual(msg.level_tag, 'information')

    @override_settings(MESSAGE_TAGS={
        constants.INFO: 'custom-info',
        constants.DEBUG: 'custom-debug',
        constants.WARNING: '',
        constants.ERROR: 'danger',
        50: 'critical',
    })
    def test_level_tag_override_settings_multiple(self):
        """Test that @override_settings works with multiple custom tags."""
        msg_info = Message(constants.INFO, 'Info message')
        self.assertEqual(msg_info.level_tag, 'custom-info')

        msg_debug = Message(constants.DEBUG, 'Debug message')
        self.assertEqual(msg_debug.level_tag, 'custom-debug')

        msg_warning = Message(constants.WARNING, 'Warning message')
        self.assertEqual(msg_warning.level_tag, '')

        msg_error = Message(constants.ERROR, 'Error message')
        self.assertEqual(msg_error.level_tag, 'danger')

        msg_success = Message(constants.SUCCESS, 'Success message')
        # SUCCESS should still have default tag since it's not overridden
        self.assertEqual(msg_success.level_tag, 'success')

        msg_custom = Message(50, 'Critical message')
        self.assertEqual(msg_custom.level_tag, 'critical')

    def test_level_tag_resets_after_override(self):
        """Test that level tags reset to defaults after @override_settings context."""
        # First, verify default behavior
        msg = Message(constants.INFO, 'Test message')
        self.assertEqual(msg.level_tag, 'info')

        # Apply override_settings
        with override_settings(MESSAGE_TAGS={constants.INFO: 'custom'}):
            msg_override = Message(constants.INFO, 'Test message')
            self.assertEqual(msg_override.level_tag, 'custom')

        # Verify it resets after context
        msg_after = Message(constants.INFO, 'Test message')
        self.assertEqual(msg_after.level_tag, 'info')
