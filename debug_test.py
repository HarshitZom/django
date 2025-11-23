"""
Debug script to trace the execution path
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')
django.setup()

from django.db.models import F, Sum
from tests.aggregation.models import Book

# Create some test data
Book.objects.all().delete()
for i in range(1, 6):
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

# Test case
qs = Book.objects.annotate(idx=F("id"))
print(f"After annotate, annotations: {qs.query.annotations}")

# Try to get the aggregate query
query = qs.query.chain()
aggregate_expr = Sum("id", default=0)
print(f"\nOriginal aggregate: {aggregate_expr}")
print(f"  has default: {aggregate_expr.default}")

# Add the annotation (this is what aggregate() does)
query.add_annotation(aggregate_expr, 'id__sum', is_summary=True)
annotation = query.annotations['id__sum']
print(f"\nAfter resolve_expression, annotation: {annotation}")
print(f"  type: {type(annotation).__name__}")
print(f"  is_summary: {annotation.is_summary}")
print(f"  contains_aggregate: {annotation.contains_aggregate}")
if hasattr(annotation, 'get_source_expressions'):
    print(f"  source_expressions: {annotation.get_source_expressions()}")
