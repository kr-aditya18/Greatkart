from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django import template
from django.conf import settings

register = template.Library()


def _group_indian(digits):
    """1234567 -> 12,34,567 (last three digits, then pairs)."""
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    pairs = []
    while head:
        pairs.insert(0, head[-2:])
        head = head[:-2]
    return ','.join(pairs + [tail])


@register.filter
def inr(value):
    """Format a number as rupees with Indian digit grouping: 123456 -> ₹1,23,456."""
    if value is None or value == '':
        return ''
    try:
        amount = Decimal(str(value))
    except InvalidOperation:
        return ''
    if not amount.is_finite():
        return ''
    whole = int(amount.quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    sign = '-' if whole < 0 else ''
    return f'{sign}{settings.CURRENCY_SYMBOL}{_group_indian(str(abs(whole)))}'


@register.simple_tag
def free_delivery(subtotal):
    """How close the cart is to free delivery: {reached, remaining, percent}."""
    threshold = settings.FREE_DELIVERY_ABOVE
    try:
        subtotal = float(subtotal or 0)
    except (TypeError, ValueError):
        subtotal = 0
    remaining = max(threshold - subtotal, 0)
    percent = 100 if threshold <= 0 else max(0, min(100, int(subtotal * 100 / threshold)))
    return {'reached': subtotal >= threshold, 'remaining': remaining, 'percent': percent}
