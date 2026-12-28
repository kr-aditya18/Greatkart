from django.conf import settings

def site_url(request):
    return {
        'SITE_URL': settings.SITE_URL
    }


def site(request):
    """Store-wide settings the templates need (name, currency, delivery, returns)."""
    return {
        'SITE_NAME': settings.SITE_NAME,
        'CURRENCY_SYMBOL': settings.CURRENCY_SYMBOL,
        'FREE_DELIVERY_ABOVE': settings.FREE_DELIVERY_ABOVE,
        'RETURN_WINDOW_DAYS': settings.RETURN_WINDOW_DAYS,
        'INR_PER_USD': settings.INR_PER_USD,
        'DEMO_MODE': settings.DEMO_MODE,
    }
