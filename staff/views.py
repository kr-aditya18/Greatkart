import datetime
from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from greatkart.currency import to_usd
from orders.models import Order, OrderProduct, ReturnRequest
from store.models import Product, ReviewRating

from .forms import ProductForm

PER_PAGE = 20


def is_staff_user(u):
    return bool(u.is_authenticated and u.is_active and (u.is_staff or u.is_superadmin))


def staff_required(view):
    """Only signed-in staff get in. Everyone else goes to the staff sign-in page."""
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if is_staff_user(request.user):
            return view(request, *args, **kwargs)
        return redirect(f"{reverse('staff_login')}?next={request.path}")
    return wrapped


def _page(request, qs):
    return Paginator(qs, PER_PAGE).get_page(request.GET.get('page'))


def _counts():
    paid = Order.objects.filter(is_ordered=True)
    return {
        'to_pack': paid.filter(status='New').count(),
        'open_returns': ReturnRequest.objects.filter(status='Requested').count(),
        'hidden_reviews': ReviewRating.objects.filter(status=False).count(),
    }


def _render(request, template, ctx, active):
    ctx.update({'active': active, 'badges': _counts()})
    return render(request, template, ctx)


def staff_login(request):
    if is_staff_user(request.user):
        return redirect('staff_dashboard')
    error = ''
    if request.method == 'POST':
        user = authenticate(request, email=request.POST.get('email', '').strip(), password=request.POST.get('password', ''))
        if user and is_staff_user(user):
            login(request, user)
            nxt = request.GET.get('next', '')
            return redirect(nxt if nxt.startswith('/staff/') else 'staff_dashboard')
        error = 'That email and password do not match a staff account.'
    return render(request, 'staff/login.html', {'error': error})


def staff_logout(request):
    logout(request)
    return redirect('staff_login')


@staff_required
def dashboard(request):
    paid = Order.objects.filter(is_ordered=True).exclude(status='Cancelled')
    today = timezone.now().date()
    start = today - datetime.timedelta(days=13)
    by_day = {r['d']: r['t'] for r in paid.filter(created_at__date__gte=start)
              .annotate(d=TruncDate('created_at')).values('d').annotate(t=Sum('order_total'))}
    days = [start + datetime.timedelta(days=i) for i in range(14)]
    series = [{'day': d, 'total': by_day.get(d, 0)} for d in days]
    top = max([s['total'] for s in series] + [1])
    for s in series:
        s['pct'] = round(s['total'] / top * 100)
    refunded = ReturnRequest.objects.filter(status='Refunded').aggregate(t=Sum('refund_amount'))['t'] or 0
    ctx = {
        'revenue': paid.aggregate(t=Sum('order_total'))['t'] or 0,
        'orders': paid.count(),
        'to_pack': paid.filter(status__in=['New', 'Accepted']).count(),
        'in_transit': paid.filter(status__in=['Shipped', 'Out for delivery']).count(),
        'refunded': refunded,
        'series': series,
        'low_stock': Product.objects.filter(is_available=True, stock__lt=8).order_by('stock')[:5],
        'open_returns': ReturnRequest.objects.exclude(status__in=['Refunded', 'Rejected']).count(),
        'latest': Order.objects.filter(is_ordered=True).order_by('-created_at')[:6],
    }
    return _render(request, 'staff/dashboard.html', ctx, 'dashboard')


@staff_required
def products(request):
    q = request.GET.get('q', '').strip()
    qs = Product.objects.select_related('category').order_by('-created_date')
    if q:
        qs = qs.filter(Q(product_name__icontains=q) | Q(category__category_name__icontains=q))
    return _render(request, 'staff/products.html', {'page': _page(request, qs), 'q': q}, 'products')


@staff_required
def product_edit(request, pk=None):
    product = get_object_or_404(Product, pk=pk) if pk else None
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == 'POST' and form.is_valid():
        saved = form.save()
        messages.success(request, f'Saved {saved.product_name}.')
        return redirect('staff_products')
    return _render(request, 'staff/product_form.html', {'form': form, 'product': product}, 'products')


@staff_required
@require_POST
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if OrderProduct.objects.filter(product=product).exists():
        product.is_available = False
        product.save()
        messages.info(request, f'{product.product_name} has past orders, so it was hidden from the store instead of deleted.')
    else:
        name = product.product_name
        product.delete()
        messages.success(request, f'Deleted {name}.')
    return redirect('staff_products')


ORDER_TABS = {
    'all': None,
    'pack': ['New', 'Accepted'],
    'transit': ['Shipped', 'Out for delivery'],
    'done': ['Completed'],
}


@staff_required
def orders(request):
    tab = request.GET.get('tab', 'all')
    tab = tab if tab in ORDER_TABS else 'all'
    base = Order.objects.filter(is_ordered=True).select_related('payment').order_by('-created_at')
    counts = {k: (base.count() if v is None else base.filter(status__in=v).count()) for k, v in ORDER_TABS.items()}
    qs = base if ORDER_TABS[tab] is None else base.filter(status__in=ORDER_TABS[tab])
    page = _page(request, qs)
    for o in page:
        o.usd = to_usd(o.order_total)
    return _render(request, 'staff/orders.html', {'page': page, 'tab': tab, 'counts': counts}, 'orders')


@staff_required
@require_POST
def order_advance(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, is_ordered=True)
    if order.advance(request.POST.get('tracking_number', '').strip()[:40]):
        messages.success(request, f'Order {order.order_number} is now {order.get_status_display().lower()}.')
    return redirect(request.POST.get('next') if (request.POST.get('next') or '').startswith('/staff/') else 'staff_orders')


RETURN_TABS = {'all': None, 'open': ['Requested', 'Approved', 'Picked up'], 'closed': ['Refunded', 'Rejected']}


@staff_required
def returns(request):
    tab = request.GET.get('tab', 'all')
    tab = tab if tab in RETURN_TABS else 'all'
    qs = ReturnRequest.objects.select_related('order', 'order__payment', 'order_product__product')
    if RETURN_TABS[tab]:
        qs = qs.filter(status__in=RETURN_TABS[tab])
    return _render(request, 'staff/returns.html', {'page': _page(request, qs), 'tab': tab}, 'returns')


@staff_required
@require_POST
def return_action(request, pk):
    ret = get_object_or_404(ReturnRequest, pk=pk)
    action = request.POST.get('action')
    if action == 'reject' and ret.reject():
        messages.info(request, f'{ret.code} rejected.')
    elif action == 'advance' and ret.advance():
        if ret.status == 'Refunded':
            messages.success(request, f'{ret.code} marked refunded (${ret.refund_usd()}). Send the money from your PayPal dashboard against payment {ret.order.payment.payment_id if ret.order.payment else ""}.')
        else:
            messages.success(request, f'{ret.code} is now {ret.status.lower()}.')
    return redirect(f"{reverse('staff_returns')}?tab={request.POST.get('tab', 'all')}")


@staff_required
def reviews(request):
    qs = ReviewRating.objects.select_related('product', 'user').prefetch_related('images').order_by('-created_at')
    return _render(request, 'staff/reviews.html', {'page': _page(request, qs)}, 'reviews')


@staff_required
@require_POST
def review_toggle(request, pk):
    r = get_object_or_404(ReviewRating, pk=pk)
    r.status = not r.status
    r.save()
    messages.success(request, 'Review is now ' + ('published.' if r.status else 'hidden.'))
    return redirect('staff_reviews')


@staff_required
@require_POST
def review_delete(request, pk):
    get_object_or_404(ReviewRating, pk=pk).delete()
    messages.success(request, 'Review deleted.')
    return redirect('staff_reviews')
