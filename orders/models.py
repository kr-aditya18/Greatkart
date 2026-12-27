from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone
from accounts.models import Account
from store.models import Product, Variation



class Payment(models.Model):
    user = models.ForeignKey(Account, on_delete=models.CASCADE)
    payment_id = models.CharField(max_length=100)
    payment_method = models.CharField(max_length=100)
    amount_paid = models.CharField(max_length=100) # this is the total amount paid
    status = models.CharField(max_length=100)
    amount_usd = models.CharField(max_length=20, blank=True)  # what PayPal actually charged
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.payment_id


class Order(models.Model):
    STATUS = (
        ('New', 'Placed'),
        ('Accepted', 'Packed'),
        ('Shipped', 'Shipped'),
        ('Out for delivery', 'Out for delivery'),
        ('Completed', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    )
    # The delivery steps in order. Cancelled sits outside the flow.
    FLOW = ['New', 'Accepted', 'Shipped', 'Out for delivery', 'Completed']

    user = models.ForeignKey(Account, on_delete=models.SET_NULL, null=True)
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, blank=True, null=True)
    order_number = models.CharField(max_length=20)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    phone = models.CharField(max_length=15)
    email = models.EmailField(max_length=50)
    address_line_1 = models.CharField(max_length=50)
    address_line_2 = models.CharField(max_length=50, blank=True)
    country = models.CharField(max_length=50)
    state = models.CharField(max_length=50)
    city = models.CharField(max_length=50)
    order_note = models.CharField(max_length=100, blank=True)
    order_total = models.FloatField()
    tax = models.FloatField()
    discount = models.FloatField(default=0)
    coupon_code = models.CharField(max_length=40, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default='New')
    tracking_number = models.CharField(max_length=40, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    ip = models.CharField(blank=True, max_length=20)
    is_ordered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


    def full_name(self):
        return f'{self.first_name} {self.last_name}'

    def next_status(self):
        if self.status in self.FLOW and self.status != self.FLOW[-1]:
            return self.FLOW[self.FLOW.index(self.status) + 1]
        return None

    def next_action_label(self):
        return {'New': 'Mark packed', 'Accepted': 'Mark shipped', 'Shipped': 'Out for delivery',
                'Out for delivery': 'Mark delivered'}.get(self.status, '')

    def step_index(self):
        return self.FLOW.index(self.status) if self.status in self.FLOW else -1

    def advance(self, tracking_number=''):
        nxt = self.next_status()
        if not nxt:
            return False
        self.status = nxt
        if nxt == 'Shipped':
            self.tracking_number = tracking_number or self.tracking_number or f'GKT{self.order_number}'
        if nxt == 'Completed':
            self.delivered_at = timezone.now()
        self.save()
        return True

    def return_deadline(self):
        if self.status != 'Completed':
            return None
        return (self.delivered_at or self.updated_at) + timedelta(days=settings.RETURN_WINDOW_DAYS)

    def can_return(self):
        deadline = self.return_deadline()
        return bool(deadline and timezone.now() <= deadline)

    def full_address(self):
        return f'{self.address_line_1} {self.address_line_2}'

    def __str__(self):
        return self.first_name


class OrderProduct(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, blank=True, null=True)
    user = models.ForeignKey(Account, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    variations = models.ManyToManyField(Variation, blank=True)
    quantity = models.IntegerField()
    product_price = models.FloatField()
    ordered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.product.product_name


class ReturnRequest(models.Model):
    STATUS = (
        ('Requested', 'Requested'),
        ('Approved', 'Approved'),
        ('Picked up', 'Picked up'),
        ('Refunded', 'Refunded'),
        ('Rejected', 'Rejected'),
    )
    NEXT = {'Requested': 'Approved', 'Approved': 'Picked up', 'Picked up': 'Refunded'}

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='returns')
    order_product = models.ForeignKey(OrderProduct, on_delete=models.CASCADE, related_name='returns')
    user = models.ForeignKey(Account, on_delete=models.CASCADE)
    reason = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=STATUS, default='Requested')
    refund_amount = models.FloatField(default=0)  # in rupees, includes this item's share of tax and discount
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'RT-{self.pk} {self.order.order_number}'

    @property
    def code(self):
        return f'RT-{self.pk}'

    def refund_usd(self):
        from greatkart.currency import to_usd
        return to_usd(self.refund_amount)

    def next_label(self):
        return {'Requested': 'Approve', 'Approved': 'Mark picked up', 'Picked up': 'Record refund'}.get(self.status, '')

    def advance(self):
        nxt = self.NEXT.get(self.status)
        if not nxt:
            return False
        self.status = nxt
        self.save()
        return True

    def reject(self):
        if self.status != 'Requested':
            return False
        self.status = 'Rejected'
        self.save()
        return True


def refund_amount_for(order_product):
    """The item's share of what the customer paid (tax and coupon included)."""
    order = order_product.order
    lines = OrderProduct.objects.filter(order=order)
    subtotal = sum(l.product_price * l.quantity for l in lines)
    if not subtotal:
        return 0
    share = (order_product.product_price * order_product.quantity) / subtotal
    return round(order.order_total * share)
