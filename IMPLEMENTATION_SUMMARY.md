# Implementation Summary: Permit Migrations in Non-Namespace Packages Without __file__

## Overview
This implementation improves Django's migration loader to support frozen Python environments by making the namespace package check more specific and compliant with Python's documented import API.

## Problem
Previously, Django's migration loader rejected any module without a `__file__` attribute, assuming it was a PEP 420 namespace package. However, in frozen Python environments (e.g., PyInstaller, cx_Freeze), regular packages may not have `__file__` set by default, even though they are not namespace packages.

## Solution
The fix updates the namespace package detection in `django/db/migrations/loader.py` to check both:
1. Whether `__file__` is absent
2. Whether `__path__` is NOT a list

According to Python's documentation:
- **Namespace packages** have a custom iterable type for `__path__` (not a list)
- **Regular packages** have a list for `__path__`
- `__file__` is optional and may not be set in certain environments

## Changes Made

### 1. Updated `django/db/migrations/loader.py`
**Lines 91-99:**
```python
# PEP 420 namespace packages have a __path__ that is not a list.
# Regular packages should have __file__ set, but in frozen
# environments it may not be set, so we check __path__ instead.
if (
    getattr(module, '__file__', None) is None and
    not isinstance(getattr(module, '__path__', None), list)
):
    self.unmigrated_apps.add(app_config.label)
    continue
```

**Previous logic:**
```python
if getattr(module, '__file__', None) is None:
    self.unmigrated_apps.add(app_config.label)
    continue
```

### 2. Added Test Case
**File:** `tests/migrations/test_loader.py`

Added `test_loading_package_without_file()` method to `LoaderTests` class:
- Imports a migrations module normally
- Verifies it has a list `__path__`
- Removes the `__file__` attribute to simulate a frozen environment
- Loads migrations using MigrationLoader
- Verifies migrations are found correctly
- Restores the `__file__` attribute

## Test Results
All 563 migration tests pass, including:
- ✓ `test_loading_namespace_package` - Namespace packages are still rejected
- ✓ `test_loading_package_without_file` - Regular packages without `__file__` are now accepted
- ✓ `test_load_empty_dir` - Empty directories are still rejected
- ✓ All 23 LoaderTests pass
- ✓ All 563 migration tests pass

## Behavior Changes
### Normal Python Environments
- **No change**: Behavior remains identical as all regular packages have `__file__` set

### Frozen Python Environments
- **Before**: Django would reject migrations from packages without `__file__`
- **After**: Django correctly loads migrations from regular packages that lack `__file__` but have a list `__path__`

### PEP 420 Namespace Packages
- **No change**: Still correctly rejected as they lack a list `__path__`

## Compliance with Python Standards
This implementation aligns with Python's documented import system:
- [__file__ documentation](https://docs.python.org/3/reference/import.html#__file__): States that `__file__` is optional
- [Namespace packages](https://docs.python.org/3/reference/import.html#namespace-packages): States they use a custom iterable type for `__path__`, not a list
- CPython implementation: Uses `_NamespacePath` for namespace packages, which is not a list

## Related Issues
- This addresses the feature request to support Django in frozen Python environments
- Does not enable any other Django features in frozen environments at this time
- Focuses solely on migration loading capability
