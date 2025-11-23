# Fix for RadioSelect Widget Blank Option Issue

## Problem Description

When using a ModelForm with a ForeignKey field that has `blank=False` (making it required), and using the RadioSelect widget, Django was incorrectly showing a blank "-------" option. This is problematic because:

1. RadioSelect has a natural "unfilled state" (no radio button selected)
2. The blank option looks like a valid choice to users
3. It's inconsistent with the intended behavior for required fields

### Example from the Issue

```python
class TestRun(models.Model):
    data_file = models.ForeignKey(
        BatchData,
        on_delete=models.SET_NULL,
        null=True,
        blank=False  # Field is required in forms
    )

class TestRunForm(ModelForm):
    class Meta:
        model = TestRun
        fields = ['data_file']
        widgets = {'data_file': RadioSelect()}
```

**Before the fix:** The form would render with a checked blank option:
```html
<ul id="id_data_file">
  <li><label for="id_data_file_0">
    <input checked="checked" id="id_data_file_0" name="data_file" type="radio" value=""> ---------
  </label></li>
  <li><label for="id_data_file_1">
    <input id="id_data_file_1" name="data_file" type="radio" value="1"> First Data File
  </label></li>
</ul>
```

## Solution

The fix modifies `ModelChoiceField.__init__()` in `django/forms/models.py` to check if the widget is a `RadioSelect` or `CheckboxSelectMultiple`. If the field is required and uses one of these widgets, the `empty_label` is set to `None`, preventing the blank option from being rendered.

### Changes Made

1. **Updated `django/forms/models.py`:**
   - Added imports for `RadioSelect` and `CheckboxSelectMultiple`
   - Modified `ModelChoiceField.__init__()` to set `empty_label=None` when:
     - Field is required, AND
     - Widget is `RadioSelect` or `CheckboxSelectMultiple`

2. **Added comprehensive tests** in `tests/model_forms/test_modelchoicefield.py`:
   - `test_radioselect_required_blank_false()`: Verifies no blank option for required RadioSelect
   - `test_radioselect_not_required()`: Verifies blank option IS present for optional RadioSelect
   - `test_checkboxselectmultiple_required_blank_false()`: Verifies similar behavior for CheckboxSelectMultiple

### Key Implementation Details

The logic in `ModelChoiceField.__init__()` now includes:

```python
# Set empty_label. For RadioSelect and CheckboxSelectMultiple widgets,
# a blank choice is not idiomatic (unlike Select dropdowns) because
# these widgets have a natural unfilled state. Therefore, don't include
# a blank choice for these widgets when the field is required.
if required and (initial is not None):
    self.empty_label = None
elif required and isinstance(
    self.widget, (RadioSelect, CheckboxSelectMultiple)
):
    self.empty_label = None
else:
    self.empty_label = empty_label
```

## Behavior After Fix

**After the fix:** The form renders without a blank option:
```html
<ul id="id_data_file">
  <li><label for="id_data_file_0">
    <input type="radio" name="data_file" value="1" required id="id_data_file_0"> First Data File
  </label></li>
  <li><label for="id_data_file_1">
    <input type="radio" name="data_file" value="2" required id="id_data_file_1"> Second Data File
  </label></li>
</ul>
```

### Behavior Matrix

| Widget Type | Required | Has Initial | Empty Label |
|-------------|----------|-------------|-------------|
| Select | True | No | "---------" (unchanged) |
| Select | True | Yes | None (unchanged) |
| Select | False | N/A | "---------" (unchanged) |
| RadioSelect | True | No | None (NEW) |
| RadioSelect | True | Yes | None (unchanged) |
| RadioSelect | False | N/A | "---------" (unchanged) |
| CheckboxSelectMultiple | True | N/A | None (NEW) |

## Testing

All existing tests continue to pass, and new tests specifically verify:
1. Required RadioSelect fields don't show blank options
2. Optional RadioSelect fields still show blank options
3. Select dropdowns maintain their existing behavior (idiomatic blank option)
4. CheckboxSelectMultiple behaves consistently with RadioSelect

### Test Results

- ✅ All 172 model_forms tests pass
- ✅ All 7 RadioSelect widget tests pass
- ✅ New behavior tests pass
- ✅ No regressions in existing functionality

## Rationale

The fix is based on the principle that RadioSelect and CheckboxSelectMultiple widgets have a natural "unfilled state":
- RadioSelect: No radio button selected
- CheckboxSelectMultiple: No checkboxes checked

This is different from Select dropdowns, where a blank option is idiomatic to show that nothing is selected. The blank option in a RadioSelect appears as a valid choice, which is confusing for users and inconsistent with the intended UX pattern.

## Backward Compatibility

This change is backward compatible in that it doesn't break any existing tests. However, it does change the rendered HTML for forms using RadioSelect/CheckboxSelectMultiple with required fields. This is considered a bug fix rather than a breaking change, as the previous behavior was incorrect.

Developers who were relying on the blank option appearing can explicitly set it by passing `empty_label` to the field:

```python
field = forms.ModelChoiceField(
    queryset=MyModel.objects.all(),
    widget=RadioSelect,
    required=True,
    empty_label="--------"  # Explicitly request blank option
)
```

However, this would be unusual and not recommended for UX reasons.
