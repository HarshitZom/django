#!/usr/bin/env python
"""Debug script to understand the bug"""
import re

named_group_matcher = re.compile(r'\(\?P(<\w+>)')

def replace_named_groups_debug(pattern):
    """Debug version with print statements"""
    print(f"Processing pattern: {pattern}")
    named_group_indices = [
        (m.start(0), m.end(0), m.group(1))
        for m in named_group_matcher.finditer(pattern)
    ]
    print(f"Found named groups: {named_group_indices}")

    group_pattern_and_name = []
    for start, end, group_name in named_group_indices:
        print(f"\n  Processing group {group_name} starting at {start}, end at {end}")
        print(f"  Pattern substring from end: '{pattern[end:]}'")

        unmatched_open_brackets, prev_char = 1, None
        found_closing = False
        for idx, val in enumerate(pattern[end:]):
            print(f"    idx={idx}, val='{val}', unmatched={unmatched_open_brackets}, prev_char='{prev_char}'")

            if unmatched_open_brackets == 0:
                print(f"    -> Brackets balanced at idx={idx}")
                group_pattern_and_name.append((pattern[start:end + idx], group_name))
                found_closing = True
                break

            if val == '(' and prev_char != '\\':
                unmatched_open_brackets += 1
            elif val == ')' and prev_char != '\\':
                unmatched_open_brackets -= 1
            prev_char = val

        if not found_closing:
            print(f"  -> WARNING: Never found closing bracket for group {group_name}!")
            print(f"     unmatched_open_brackets = {unmatched_open_brackets}")

    print(f"\nGroup patterns to replace: {group_pattern_and_name}")

    for group_pattern, group_name in group_pattern_and_name:
        pattern = pattern.replace(group_pattern, group_name)

    return pattern


# Test the problematic case
pattern = r'entries/(?P<pk>[^/.]+)/relationships/(?P<related_field>\w+)'
result = replace_named_groups_debug(pattern)
print(f"\n\nFinal result: {result}")
