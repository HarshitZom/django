import decimal

from django.db import models


class Cash(decimal.Decimal):
    currency = 'USD'


class CashField(models.DecimalField):
    def __init__(self, **kwargs):
        kwargs['max_digits'] = 20
        kwargs['decimal_places'] = 2
        super().__init__(**kwargs)

    def from_db_value(self, value, expression, connection):
        cash = Cash(value)
        cash.vendor = connection.vendor
        return cash


class CashModel(models.Model):
    cash = CashField()


class MyIntWrapper:
    """Wrapper class for integer values to test from_db_value on AutoField."""
    def __init__(self, value):
        self.value = int(value)

    def __int__(self):
        return self.value

    def __repr__(self):
        return f'<MyIntWrapper: {self.value}>'

    def __eq__(self, other):
        if isinstance(other, MyIntWrapper):
            return self.value == other.value
        return self.value == other


class MyAutoField(models.BigAutoField):
    """Custom AutoField that wraps returned values."""
    def from_db_value(self, value, expression, connection):
        if value is None:
            return None
        return MyIntWrapper(value)

    def get_prep_value(self, value):
        if value is None:
            return None
        return int(value)


class AutoModel(models.Model):
    """Model to test from_db_value on AutoField during insert."""
    id = MyAutoField(primary_key=True)
