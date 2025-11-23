#!/usr/bin/env python
"""Test script to reproduce the replace_named_groups bug"""
import re

# Copy the function from utils.py to test standalone
named_group_matcher = re.compile(r'\(\?P(<\w+>)')

def replace_named_groups(pattern):
    r"""
    Find named groups in `pattern` and replace them with the group name. E.g.,
    1. ^(?P<a>\w+)/b/(\w+)$ ==> ^<a>/b/(\w+)$
    2. ^(?P<a>\w+)/b/(?P<c>\w+)/$ ==> ^<a>/b/<c>/$
    """
    named_group_indices = [
        (m.start(0), m.end(0), m.group(1))
        for m in named_group_matcher.finditer(pattern)
    ]
    # Tuples of (named capture group pattern, group name).
    group_pattern_and_name = []
    # Loop over the groups and their start and end indices.
    for start, end, group_name in named_group_indices:
        # Handle nested parentheses, e.g. '^(?P<a>(x|y))/b'.
        unmatched_open_brackets, prev_char = 1, None
        for idx, val in enumerate(pattern[end:]):
            # If brackets are balanced, the end of the string for the current
            # named capture group pattern has been reached.
            if unmatched_open_brackets == 0:
                group_pattern_and_name.append((pattern[start:end + idx], group_name))
                break

            # Check for unescaped `(` and `)`. They mark the start and end of a
            # nested group.
            if val == '(' and prev_char != '\\':
                unmatched_open_brackets += 1
            elif val == ')' and prev_char != '\\':
                unmatched_open_brackets -= 1
            prev_char = val

    # Replace the string for named capture groups with their group names.
    for group_pattern, group_name in group_pattern_and_name:
        pattern = pattern.replace(group_pattern, group_name)
    return pattern


# Test cases
test_cases = [
    (r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)',
     'entries/<pk>/relationships/<related_field>'),
    (r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)/',
     'entries/<pk>/relationships/<related_field>/'),
    (r'^(?P<a>\w+)/b/(\w+)$',
     '^<a>/b/(\w+)$'),
    (r'^(?P<a>\w+)/b/(?P<c>\w+)/$',
     '^<a>/b/<c>/$'),
]

print("Testing replace_named_groups function:\n")
all_passed = True
for pattern, expected in test_cases:
    result = replace_named_groups(pattern)
    passed = result == expected
    all_passed = all_passed and passed

    print(f"Input:    {pattern}")
    print(f"Expected: {expected}")
    print(f"Actual:   {result}")
    print(f"Status:   {'✓ PASS' if passed else '✗ FAIL'}")
    print()

print(f"\n{'All tests passed!' if all_passed else 'Some tests FAILED!'}")
