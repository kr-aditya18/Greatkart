from django.shortcuts import render, redirect
from django.http import HttpResponse, JsonResponse
from carts.models import CartItem
from .forms import OrderForm
import datetime
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from greatkart.currency import to_usd
from .models import Order, Payment, OrderProduct, ReturnRequest, refund_amount_for
import json
from store.models import Product
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.db.models import F
from django.contrib import messages
from coupons.models import Coupon
from coupons.utils import cart_totals, SESSION_KEY as COUPON_SESSION_KEY


def payments(request):
    body = json.loads(request.body)
    order = Order.objects.get(user=request.user, is_ordered=False, order_number=body['orderID'])

    # Store transaction details inside Payment model
    payment = Payment(
        user = request.user,
        payment_id = body['transID'],
        payment_method = body['payment_method'],
        amount_paid = order.order_total,
        amount_usd = str(to_usd(order.order_total)),
        status = body['status'],
    )
    payment.save()

    order.payment = payment
    order.is_ordered = True
    order.save()

    # Count the coupon use and clear it from the session
    if order.coupon_code:
        Coupon.objects.filter(code__iexact=order.coupon_code).update(used_count=F('used_count') + 1)
    request.session.pop(COUPON_SESSION_KEY, None)

    # Move the cart items to Order Product table
    cart_items = CartItem.objects.filter(user=request.user)

    for item in cart_items:
        orderproduct = OrderProduct()
        orderproduct.order_id = order.id
        orderproduct.payment = payment
        orderproduct.user_id = request.user.id
        orderproduct.product_id = item.product_id
        orderproduct.quantity = item.quantity
        orderproduct.product_price = item.product.price
        orderproduct.ordered = True
        orderproduct.save()

        cart_item = CartItem.objects.get(id=item.id)
        product_variation = cart_item.variations.all()
        orderproduct = OrderProduct.objects.get(id=orderproduct.id)
        orderproduct.variations.set(product_variation)
        orderproduct.save()


        # Reduce the quantity of the sold products
        product = Product.objects.get(id=item.product_id)
        product.stock -= item.quantity
        product.save()

    # Clear cart
    CartItem.objects.filter(user=request.user).delete()

    # Send order recieved email to customer
    mail_subject = 'Thank you for your order!'
    message = render_to_string('orders/order_recieved_email.html', {
        'user': request.user,
        'order': order,
    })
    to_email = request.user.email
    send_email = EmailMessage(mail_subject, message, to=[to_email])
    send_email.send()

    # Send order number and transaction id back to sendData method via JsonResponse
    data = {
        'order_number': order.order_number,
        'transID': payment.payment_id,
    }
    return JsonResponse(data)

def place_order(request, total=0, quantity=0,):
    current_user = request.user

    # If the cart count is less than or equal to 0, then redirect back to shop
    cart_items = CartItem.objects.filter(user=current_user)
    cart_count = cart_items.count()
    if cart_count <= 0:
        return redirect('store')

    grand_total = 0
    tax = 0
    for cart_item in cart_items:
        total += (cart_item.product.price * cart_item.quantity)
        quantity += cart_item.quantity
    totals = cart_totals(request, total)
    tax = totals['tax']
    grand_total = totals['grand_total']
    discount = totals['discount']
    coupon = totals['coupon']

    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            # Store all the billing information inside Order table
            data = Order()
            data.user = current_user
            data.first_name = form.cleaned_data['first_name']
            data.last_name = form.cleaned_data['last_name']
            data.phone = form.cleaned_data['phone']
            data.email = form.cleaned_data['email']
            data.address_line_1 = form.cleaned_data['address_line_1']
            data.address_line_2 = form.cleaned_data['address_line_2']
            data.country = form.cleaned_data['country']
            data.state = form.cleaned_data['state']
            data.city = form.cleaned_data['city']
            data.order_note = form.cleaned_data['order_note']
            data.order_total = grand_total
            data.tax = tax
            data.discount = discount
            data.coupon_code = coupon.code if coupon else ''
            data.ip = request.META.get('REMOTE_ADDR')
            data.save()
            # Generate order number
            yr = int(datetime.date.today().strftime('%Y'))
            dt = int(datetime.date.today().strftime('%d'))
            mt = int(datetime.date.today().strftime('%m'))
            d = datetime.date(yr,mt,dt)
            current_date = d.strftime("%Y%m%d") #20210305
            order_number = current_date + str(data.id)
            data.order_number = order_number
            data.save()

            order = Order.objects.get(user=current_user, is_ordered=False, order_number=order_number)
            context = {
                'order': order,
                'cart_items': cart_items,
                'total': total,
                'tax': tax,
                'discount': discount,
                'coupon': coupon,
                'grand_total': grand_total,
                'paypal_amount': str(to_usd(grand_total)),
            }
            return render(request, 'orders/payments.html', context)
        messages.error(request, 'Please check the details you entered.')
        return redirect('checkout')
    else:
        return redirect('checkout')


def order_complete(request):
    order_number = request.GET.get('order_number')
    transID = request.GET.get('payment_id')

    try:
        order = Order.objects.get(order_number=order_number, is_ordered=True)
        ordered_products = OrderProduct.objects.filter(order_id=order.id)

        subtotal = 0
        for i in ordered_products:
            subtotal += i.product_price * i.quantity

        payment = Payment.objects.get(payment_id=transID)

        context = {
            'order': order,
            'ordered_products': ordered_products,
            'order_number': order.order_number,
            'transID': payment.payment_id,
            'payment': payment,
            'subtotal': subtotal,
        }
        return render(request, 'orders/order_complete.html', context)
    except (Payment.DoesNotExist, Order.DoesNotExist):
        return redirect('home')


@login_required(login_url='login')
@require_POST
def request_return(request, orderproduct_id):
    """A customer asks to return one delivered item, inside the return window."""
    item = get_object_or_404(OrderProduct, id=orderproduct_id, user=request.user)
    order = item.order
    back = redirect('order_detail', order_id=order.order_number)
    reason = request.POST.get('reason', '').strip()[:200]
    if not order.can_return():
        messages.error(request, f'Returns are open for {settings.RETURN_WINDOW_DAYS} days after delivery.')
        return back
    if len(reason) < 3:
        messages.error(request, 'Please tell us why you are returning this item.')
        return back
    if ReturnRequest.objects.filter(order_product=item).exclude(status='Rejected').exists():
        messages.info(request, 'A return for this item is already open.')
        return back
    ReturnRequest.objects.create(order=order, order_product=item, user=request.user, reason=reason,
                                 refund_amount=refund_amount_for(item))
    messages.success(request, 'Return requested. We will email you the pickup details.')
    return back
