from .models import Wishlist


def wishlist(request):
    """Which products the signed-in user has saved, so every product card can show a filled heart."""
    ids = set()
    user = getattr(request, 'user', None)
    if user is not None and user.is_authenticated and 'admin' not in request.path and 'securelogin' not in request.path:
        ids = set(Wishlist.objects.filter(user=user).values_list('product_id', flat=True))
    return {'wishlist_ids': ids, 'wishlist_count': len(ids)}
