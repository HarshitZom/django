"""
Test to reproduce the bug where aggregate() with 'default' after annotate() crashes.
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')
sys.path.insert(0, '/app/.stitch-workspace/django')

django.setup()

from django.db.models import F, Sum
from tests.aggregation.models import Book

# Create some test data
Book.objects.all().delete()
for i in range(1, 11):
    Book.objects.create(
        isbn=f'isbn-{i}',
        name=f'Book {i}',
        pages=100 + i,
        rating=4.0,
        price=10.00 + i,
        contact_id=1,
        publisher_id=1,
        pubdate='2020-01-01'
    )

print(f"Created {Book.objects.count()} books")

# Test 1: annotate + aggregate without default (should work)
print("\nTest 1: annotate + aggregate without default")
try:
    result = Book.objects.annotate(idx=F("id")).aggregate(Sum("id"))
    print(f"✓ Success: {result}")
except Exception as e:
    print(f"✗ Failed: {e}")

# Test 2: aggregate with default (should work)
print("\nTest 2: aggregate with default (no annotate)")
try:
    result = Book.objects.aggregate(Sum("id", default=0))
    print(f"✓ Success: {result}")
except Exception as e:
    print(f"✗ Failed: {e}")

# Test 3: annotate + aggregate with default (BROKEN)
print("\nTest 3: annotate + aggregate with default")
try:
    result = Book.objects.annotate(idx=F("id")).aggregate(Sum("id", default=0))
    print(f"✓ Success: {result}")
except Exception as e:
    print(f"✗ Failed: {e}")
    import traceback
    traceback.print_exc()
