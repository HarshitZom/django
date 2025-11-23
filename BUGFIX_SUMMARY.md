# Bug Fix: Allow Overriding get_FOO_display() in Django 2.2+

## Problem
In Django 2.2+, users cannot override the `get_FOO_display()` method for model fields with choices. When a user defines their own `get_FOO_display()` method in a model class, it gets overwritten by the default implementation during field contribution.

### Example of the Issue
```python
class FooBar(models.Model):
    foo_bar = models.CharField(_("foo"), choices=[(1, 'foo'), (2, 'bar')])

    def __str__(self):
        return self.get_foo_bar_display()  # Returns 'foo' or 'bar' instead of 'something'

    def get_foo_bar_display(self):
        return "something"  # This method gets overwritten!
```

## Root Cause
The `Field.contribute_to_class()` method in `django/db/models/fields/__init__.py` (lines 765-767) was unconditionally setting the `get_FOO_display` method using `setattr()`, which overwrote any user-defined methods with the same name.

### Original Code (Buggy)
```python
if self.choices is not None:
    setattr(cls, 'get_%s_display' % self.name,
            partialmethod(cls._get_FIELD_display, field=self))
```

## Solution
Add a check to see if the method already exists on the class before setting it. This is consistent with how the code handles field descriptors on lines 763-764.

### Fixed Code
```python
if self.choices is not None:
    # Check that the method isn't already defined on the model before setting it.
    # This allows users to override get_FOO_display() methods.
    if not hasattr(cls, 'get_%s_display' % self.name):
        setattr(cls, 'get_%s_display' % self.name,
                partialmethod(cls._get_FIELD_display, field=self))
```

## Changes Made

### 1. Core Fix
**File:** `django/db/models/fields/__init__.py`
**Lines:** 765-770
**Change:** Added `hasattr()` check before setting `get_FOO_display` method

### 2. Test Model
**File:** `tests/model_fields/models.py`
**Added:** `CustomGetDisplayModel` class (lines 71-80)
```python
class CustomGetDisplayModel(models.Model):
    """Model with custom get_foo_display method."""
    foo = models.CharField(
        max_length=10,
        choices=[('a', 'A'), ('b', 'B')],
    )

    def get_foo_display(self):
        """Custom implementation that overrides the default."""
        return 'custom'
```

### 3. Test Case
**File:** `tests/model_fields/tests.py`
**Added:** `test_overriding_get_FIELD_display()` method (lines 189-199)
```python
def test_overriding_get_FIELD_display(self):
    """
    Model methods can override default get_FOO_display() behavior.
    Regression test for #31146.
    """
    obj = CustomGetDisplayModel(foo='a')
    # Custom method should return 'custom', not 'A' from choices
    self.assertEqual(obj.get_foo_display(), 'custom')
    obj.foo = 'b'
    # Custom method should still return 'custom', not 'B'
    self.assertEqual(obj.get_foo_display(), 'custom')
```

## Testing
The fix was verified through:
1. **Unit tests** - Confirmed that user-defined methods are preserved
2. **Default behavior** - Confirmed that default behavior still works when no override exists
3. **Multiple fields** - Confirmed that models with multiple fields work correctly
4. **Inheritance** - Confirmed that inherited overrides are preserved

## Backward Compatibility
This change is **fully backward compatible**:
- Models without custom `get_FOO_display()` methods continue to work exactly as before
- Models with custom `get_FOO_display()` methods now work as users expect
- No breaking changes to existing APIs or behavior

## Impact
This fix restores the ability to override `get_FOO_display()` methods, which was possible in Django 2.1 but broken in Django 2.2+. It follows the same pattern used for field descriptors in the same method.
