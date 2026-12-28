"""Coupon rules in one place, so the cart, checkout and order code all agree."""
from django.contrib import messages
from django.utils import timezone

from .models import Coupon

SESSION_KEY = "coupon_code"
TAX_PERCENT = 2


def validate_coupon(code, subtotal, user=None):
    """Return (coupon, None) if the code can be used now, otherwise (None, message)."""
    code = (code or "").strip()
    if not code:
        return None, "Enter a coupon code."
    try:
        coupon = Coupon.objects.get(code__iexact=code)
    except Coupon.DoesNotExist:
        return None, "That coupon code does not exist."
    if not coupon.is_active:
        return None, "This coupon is not active."
    now = timezone.now()
    if coupon.valid_from and now < coupon.valid_from:
        return None, "This coupon is not valid yet."
    if coupon.valid_to and now > coupon.valid_to:
        return None, "This coupon has expired."
    if coupon.usage_limit is not None and coupon.used_count >= coupon.usage_limit:
        return None, "This coupon has been fully used."
    if subtotal < coupon.min_order:
        return None, f"Add items worth {coupon.min_order - subtotal:g} more to use this coupon."
    if coupon.one_per_user and user is not None and getattr(user, "is_authenticated", False):
        from orders.models import Order
        if Order.objects.filter(user=user, is_ordered=True, coupon_code__iexact=coupon.code).exists():
            return None, "You have already used this coupon."
    return coupon, None


def discount_for(coupon, subtotal):
    if coupon.discount_type == Coupon.PERCENT:
        amount = subtotal * min(coupon.value, 100) / 100
        if coupon.max_discount:
            amount = min(amount, coupon.max_discount)
    else:
        amount = coupon.value
    return round(min(amount, subtotal), 2)


def cart_totals(request, total):
    """Totals for a cart subtotal, with the coupon from the session (if any) applied.

    Tax is charged on the amount after the discount.
    """
    coupon, discount, error = None, 0, None
    code = request.session.get(SESSION_KEY)
    if code:
        coupon, error = validate_coupon(code, total, getattr(request, "user", None))
        if coupon:
            discount = discount_for(coupon, total)
        else:
            request.session.pop(SESSION_KEY, None)
            try:
                messages.warning(request, f"Coupon {code} was removed. {error}")
            except messages.MessageFailure:
                pass
    discounted_total = max(total - discount, 0)
    tax = (TAX_PERCENT * discounted_total) / 100
    return {
        "total": total,
        "coupon": coupon,
        "discount": discount,
        "discounted_total": discounted_total,
        "tax": tax,
        "grand_total": discounted_total + tax,
    }
