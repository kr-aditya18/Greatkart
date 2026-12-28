from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings


def to_usd(amount_inr):
    """Convert a rupee amount to US dollars (2 places) for PayPal, which does not accept INR."""
    rate = Decimal(str(settings.INR_PER_USD))
    return (Decimal(str(amount_inr)) / rate).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
