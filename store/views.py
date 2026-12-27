from django.shortcuts import render, get_object_or_404, redirect
from .models import Product, ReviewRating, ProductGallery, Variation, Wishlist
from category.models import Category
from carts.models import CartItem
from django.db.models import Q, Avg, F
from django.http import JsonResponse
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from carts.views import _cart_id
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.http import HttpResponse
from .forms import ReviewForm
from django.contrib import messages
from orders.models import OrderProduct


PAGE_SIZE = 9
SORT_OPTIONS = (
    ('newest', 'Newest first'),
    ('price_low', 'Price: low to high'),
    ('price_high', 'Price: high to low'),
    ('rating', 'Best rated'),
)


def _int_or_none(value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number >= 0 else None


def available_sizes():
    """Every size that is on sale right now, in a stable order."""
    sizes = Variation.objects.sizes().values_list('variation_value', flat=True).distinct()
    order = {'XS': 0, 'S': 1, 'SM': 1, 'M': 2, 'L': 3, 'LG': 3, 'XL': 4, 'XXL': 5}
    def key(size):
        s = size.strip()
        if s.isdigit():
            return (1, int(s), s)
        return (0, order.get(s.upper(), 99), s)
    unique = {}
    for size in sizes:
        unique.setdefault(size.strip().upper(), size.strip())
    return sorted(unique.values(), key=key)


def filter_and_sort(request, products):
    """Apply the price, size and sort choices from the query string."""
    params = request.GET
    min_price = _int_or_none(params.get('min'))
    max_price = _int_or_none(params.get('max'))
    if min_price is not None:
        products = products.filter(price__gte=min_price)
    if max_price is not None:
        products = products.filter(price__lte=max_price)

    sizes = [s.strip() for s in params.getlist('size') if s.strip()]
    if sizes:
        size_query = Q()
        for size in sizes:
            size_query |= Q(variation_value__iexact=size)
        matching = Variation.objects.sizes().filter(size_query).values('product_id')
        products = products.filter(id__in=matching)

    sort = params.get('sort')
    if sort not in dict(SORT_OPTIONS):
        sort = 'newest'
    if sort == 'price_low':
        products = products.order_by('price', 'id')
    elif sort == 'price_high':
        products = products.order_by('-price', 'id')
    elif sort == 'rating':
        products = products.annotate(
            avg_rating=Avg('reviewrating__rating', filter=Q(reviewrating__status=True))
        ).order_by(F('avg_rating').desc(nulls_last=True), '-created_date', 'id')
    else:
        products = products.order_by('-created_date', 'id')

    return products, {
        'sort': sort,
        'min_price': min_price if min_price is not None else '',
        'max_price': max_price if max_price is not None else '',
        'selected_sizes': sizes,
    }


def _listing_context(request, products, extra=None):
    products, chosen = filter_and_sort(request, products)
    paginator = Paginator(products, PAGE_SIZE)
    paged_products = paginator.get_page(request.GET.get('page'))
    query = request.GET.copy()
    query.pop('page', None)
    context = {
        'products': paged_products,
        'product_count': paginator.count,
        'sort_options': SORT_OPTIONS,
        'size_options': available_sizes(),
        'query_string': query.urlencode(),
        'filters_active': bool(chosen['min_price'] != '' or chosen['max_price'] != '' or chosen['selected_sizes']),
    }
    context.update(chosen)
    if extra:
        context.update(extra)
    return context


def store(request, category_slug=None):
    current_category = None
    products = Product.objects.filter(is_available=True)
    if category_slug is not None:
        current_category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=current_category)
    context = _listing_context(request, products, {'current_category': current_category})
    return render(request, 'store/store.html', context)


def product_detail(request, category_slug, product_slug):
    try:
        single_product = Product.objects.get(category__slug=category_slug, slug=product_slug)
        in_cart = CartItem.objects.filter(cart__cart_id=_cart_id(request), product=single_product).exists()
    except Exception as e:
        raise e

    if request.user.is_authenticated:
        try:
            orderproduct = OrderProduct.objects.filter(user=request.user, product_id=single_product.id).exists()
        except OrderProduct.DoesNotExist:
            orderproduct = None
    else:
        orderproduct = None

    # Get the reviews
    reviews = ReviewRating.objects.filter(product_id=single_product.id, status=True)

    # Get the product gallery
    product_gallery = ProductGallery.objects.filter(product_id=single_product.id)

    context = {
        'single_product': single_product,
        'in_cart'       : in_cart,
        'orderproduct': orderproduct,
        'reviews': reviews,
        'product_gallery': product_gallery,
    }
    return render(request, 'store/product_detail.html', context)


def search(request):
    keyword = request.GET.get('keyword', '').strip()
    products = Product.objects.filter(is_available=True)
    if keyword:
        products = products.filter(Q(description__icontains=keyword) | Q(product_name__icontains=keyword))
    else:
        products = products.none()
    context = _listing_context(request, products, {'keyword': keyword})
    return render(request, 'store/store.html', context)


def submit_review(request, product_id):
    url = request.META.get('HTTP_REFERER')
    if request.method == 'POST':
        try:
            reviews = ReviewRating.objects.get(user__id=request.user.id, product__id=product_id)
            form = ReviewForm(request.POST, instance=reviews)
            form.save()
            messages.success(request, 'Thank you! Your review has been updated.')
            return redirect(url)
        except ReviewRating.DoesNotExist:
            form = ReviewForm(request.POST)
            if form.is_valid():
                data = ReviewRating()
                data.subject = form.cleaned_data['subject']
                data.rating = form.cleaned_data['rating']
                data.review = form.cleaned_data['review']
                data.ip = request.META.get('REMOTE_ADDR')
                data.product_id = product_id
                data.user_id = request.user.id
                data.save()
                messages.success(request, 'Thank you! Your review has been submitted.')
                return redirect(url)


def _wants_json(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


@require_POST
def wishlist_toggle(request, product_id):
    """Save the product to the wishlist, or take it off if it is already there."""
    if not request.user.is_authenticated:
        login_url = reverse('login')
        if _wants_json(request):
            return JsonResponse({'login_url': login_url}, status=401)
        messages.info(request, 'Please sign in to save products to your wishlist.')
        return redirect(login_url)

    product = get_object_or_404(Product, id=product_id, is_available=True)
    item, created = Wishlist.objects.get_or_create(user=request.user, product=product)
    if not created:
        item.delete()
    count = Wishlist.objects.filter(user=request.user).count()
    if _wants_json(request):
        return JsonResponse({'in_wishlist': created, 'count': count})

    messages.success(request, 'Saved to your wishlist.' if created else 'Removed from your wishlist.')
    back = request.META.get('HTTP_REFERER', '')
    if back and url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()}):
        return redirect(back)
    return redirect('wishlist')


def wishlist(request):
    if not request.user.is_authenticated:
        messages.info(request, 'Please sign in to see your wishlist.')
        return redirect(f"{reverse('login')}?next={reverse('wishlist')}")
    items = Wishlist.objects.filter(user=request.user, product__is_available=True).select_related('product', 'product__category')
    return render(request, 'store/wishlist.html', {'items': items})
