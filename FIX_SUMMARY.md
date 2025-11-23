# Fix for Q object `__or__` with M2M `__in` lookup issue

## Problem

When using a QuerySet with a M2M `__in` lookup inside a Q object OR condition, Django 3.2 would generate SQL with a subquery that selects ALL columns instead of just the target field, causing a "subquery must return only one column" database error.

### Example of broken query:
```python
property_groups = PropertyGroup.objects.filter(...)
queryset = Item.objects.annotate(Count("tags"))
queryset.filter(
    Q(tags__in=property_groups)  # BUG: Selects all columns
    | Q(tags__count=0)
).distinct()
```

### Root Cause

In `django/db/models/fields/related_lookups.py`, the `RelatedIn.as_sql()` method has logic to narrow down subqueries to only select the target field. However, it had two issues:

1. The original condition only ran when `has_select_fields` was `False`, but didn't account for queries with `default_cols=True` and no explicit `select` fields.

2. The logic was wrapped in a check for `not getattr(self.lhs.field.target_field, 'primary_key', False)`, which meant it would NOT fix queries where the target field is a primary key. This is common in M2M relationships where the target is the PK of the related model.

## Solution

Modified `RelatedIn.as_sql()` to:

1. Check for BOTH conditions:
   - `has_no_select`: No explicit select fields at all
   - `has_only_default_cols`: Has `default_cols=True` but no explicit `select` fields

2. For the case where the target field IS a primary key AND the query has `has_only_default_cols`, apply the fix to ensure only the PK is selected.

### Code Changes

File: `django/db/models/fields/related_lookups.py`

The fix restructures the logic in `RelatedIn.as_sql()` method (lines 88-127) to:
- Move the PK check inside the has_no_select/has_only_default_cols condition
- Add a special case for PK targets with `default_cols=True`
- Apply the fix for both non-PK targets and PK targets with default columns

## Test Case

Added `test_q_or_with_m2m_queryset_in_lookup()` in `tests/queries/tests.py` to verify:
1. Using `__id__in` with `values_list()` works (always worked)
2. Using `__in` with QuerySet now works (was broken, now fixed)
3. Both approaches yield the same results

## Impact

- Fixes regression from Django 2.2.5 to 3.2
- Ensures M2M lookups with QuerySets in Q object OR conditions work correctly
- Maintains backward compatibility for existing working queries
- No performance impact for queries that already work correctly
