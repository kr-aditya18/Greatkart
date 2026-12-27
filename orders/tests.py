import json

from django.core import mail
from django.test import TestCase
from django.urls import reverse

from carts.models import CartItem
from category.models import Category
from coupons.models import Coupon
from coupons.utils import SESSION_KEY
from store.tests import make_user, make_product
from .models import Order, OrderProduct

FORM = {
    'first_name': 'Aditya', 'last_name': 'Verma', 'phone': '9876543210', 'email': 'a@example.com',
    'address_line_1': '12 Main Road', 'address_line_2': '', 'country': 'India', 'state': 'UP', 'city': 'Noida',
    'order_note': '',
}


class PlaceOrderTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(category_name='Jeans', slug='jeans')
        self.product = make_product('Jeans One', 1000, cat, stock=10)
        self.user = make_user()
        self.client.force_login(self.user)
        CartItem.objects.create(user=self.user, product=self.product, quantity=2)

    def place(self, **extra):
        data = dict(FORM)
        data.update(extra)
        return self.client.post(reverse('place_order'), data)

    def test_order_without_coupon_is_unchanged(self):
        r = self.place()
        self.assertEqual(r.status_code, 200)
        order = Order.objects.get()
        self.assertEqual((order.order_total, order.tax, order.discount, order.coupon_code), (2040, 40, 0, ''))

    def test_order_stores_coupon_and_discounted_total(self):
        Coupon.objects.create(code='SAVE10', discount_type='percent', value=10)
        self.client.post(reverse('apply_coupon'), {'code': 'SAVE10'})
        r = self.place()
        order = Order.objects.get()
        self.assertEqual(order.discount, 200)
        self.assertEqual(order.coupon_code, 'SAVE10')
        self.assertEqual(order.tax, 36)
        self.assertEqual(order.order_total, 1836)
        self.assertEqual(r.context['grand_total'], 1836)

    def test_invalid_form_goes_back_to_checkout(self):
        r = self.place(email='not-an-email')
        self.assertRedirects(r, reverse('checkout'), fetch_redirect_response=False)
        self.assertEqual(Order.objects.count(), 0)

    def test_payment_counts_coupon_use_and_clears_session(self):
        coupon = Coupon.objects.create(code='SAVE10', discount_type='percent', value=10)
        self.client.post(reverse('apply_coupon'), {'code': 'SAVE10'})
        self.place()
        order = Order.objects.get()
        r = self.client.post(
            reverse('payments'),
            json.dumps({'orderID': order.order_number, 'transID': 'PAY-1', 'payment_method': 'PayPal', 'status': 'COMPLETED'}),
            content_type='application/json',
        )
        self.assertEqual(r.status_code, 200)
        coupon.refresh_from_db()
        self.assertEqual(coupon.used_count, 1)
        self.assertNotIn(SESSION_KEY, self.client.session)
        order.refresh_from_db()
        self.assertTrue(order.is_ordered)
        self.assertEqual(OrderProduct.objects.get().quantity, 2)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('SAVE10', mail.outbox[0].body)

    def test_used_coupon_cannot_be_applied_again_by_same_user(self):
        Coupon.objects.create(code='SAVE10', discount_type='percent', value=10, one_per_user=True)
        self.client.post(reverse('apply_coupon'), {'code': 'SAVE10'})
        self.place()
        order = Order.objects.get()
        order.is_ordered = True
        order.save()
        CartItem.objects.create(user=self.user, product=self.product, quantity=1)
        r = self.client.post(reverse('apply_coupon'), {'code': 'SAVE10'}, follow=True)
        self.assertIn('already used', ' '.join(str(m) for m in r.context['messages']))


class PayPalUsdTests(TestCase):
    def test_paypal_amount_is_the_rupee_total_in_dollars(self):
        cat = Category.objects.create(category_name='Jeans', slug='jeans')
        product = make_product('Jeans One', 8800, cat, stock=10)
        user = make_user()
        self.client.force_login(user)
        CartItem.objects.create(user=user, product=product, quantity=1)
        r = self.client.post(reverse('place_order'), FORM)
        self.assertEqual(r.context['grand_total'], 8976)
        self.assertEqual(r.context['paypal_amount'], '102.00')
