from django.contrib import messages
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from carts.utils import get_cart_items, cart_subtotal
from .utils import SESSION_KEY, validate_coupon


def _back(request, default="cart"):
    nxt = request.POST.get("next", "")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect(default)


@require_POST
def apply_coupon(request):
    code = request.POST.get("code", "")
    subtotal = cart_subtotal(get_cart_items(request))
    coupon, error = validate_coupon(code, subtotal, request.user)
    if coupon:
        request.session[SESSION_KEY] = coupon.code
        messages.success(request, f"Coupon {coupon.code} applied: {coupon.label()}.")
    else:
        messages.error(request, error)
    return _back(request)


@require_POST
def remove_coupon(request):
    if request.session.pop(SESSION_KEY, None):
        messages.info(request, "Coupon removed.")
    return _back(request)
