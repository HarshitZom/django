"""
Test that ManagementUtility correctly passes prog_name to CommandParser.
"""
from io import StringIO
from unittest import mock

from django.core.management import CommandParser, ManagementUtility
from django.test import SimpleTestCase


class ProgNameTests(SimpleTestCase):
    def test_management_utility_passes_prog_name_to_parser(self):
        """
        ManagementUtility should pass its computed prog_name to CommandParser
        instead of relying on sys.argv[0].
        """
        # Test with a custom argv where sys.argv[0] would be None or incorrect
        custom_argv = ['custom_script.py', '--settings', 'test_settings']
        utility = ManagementUtility(argv=custom_argv)

        # The utility should compute the prog_name correctly
        self.assertEqual(utility.prog_name, 'custom_script.py')

        # Mock CommandParser to capture what prog argument it receives
        original_parser_init = CommandParser.__init__
        captured_prog = []

        def mock_parser_init(self, **kwargs):
            captured_prog.append(kwargs.get('prog'))
            original_parser_init(self, **kwargs)

        with mock.patch.object(CommandParser, '__init__', mock_parser_init):
            try:
                utility.execute()
            except SystemExit:
                # execute() may call sys.exit() in some paths, that's okay
                pass

        # Verify that CommandParser was called with the prog argument
        # The first call should be from the execute() method when parsing --settings/--pythonpath
        self.assertTrue(len(captured_prog) > 0, "CommandParser should have been instantiated")
        self.assertEqual(captured_prog[0], 'custom_script.py',
                        "CommandParser should receive prog_name from ManagementUtility")

    def test_management_utility_with_main_py(self):
        """
        When argv[0] is __main__.py, prog_name should be 'python -m django'
        """
        custom_argv = ['__main__.py', 'help']
        utility = ManagementUtility(argv=custom_argv)

        # The utility should convert __main__.py to 'python -m django'
        self.assertEqual(utility.prog_name, 'python -m django')

        # Mock CommandParser to capture what prog argument it receives
        original_parser_init = CommandParser.__init__
        captured_prog = []

        def mock_parser_init(self, **kwargs):
            captured_prog.append(kwargs.get('prog'))
            original_parser_init(self, **kwargs)

        with mock.patch.object(CommandParser, '__init__', mock_parser_init):
            with mock.patch('sys.stdout', new_callable=StringIO):
                try:
                    utility.execute()
                except SystemExit:
                    pass

        # Verify that CommandParser receives the converted prog_name
        self.assertTrue(len(captured_prog) > 0, "CommandParser should have been instantiated")
        self.assertEqual(captured_prog[0], 'python -m django',
                        "CommandParser should receive the converted prog_name")
