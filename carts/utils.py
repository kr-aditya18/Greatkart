from .models import CartItem


def get_cart_items(request):
    """Active cart items for the signed-in user, or for the session cart."""
    from .views import _cart_id
    if request.user.is_authenticated:
        return CartItem.objects.filter(user=request.user, is_active=True)
    return CartItem.objects.filter(cart__cart_id=_cart_id(request), is_active=True)


def cart_subtotal(cart_items):
    return sum(item.product.price * item.quantity for item in cart_items)
