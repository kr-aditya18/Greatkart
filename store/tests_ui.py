"""Smoke tests for the customer-facing templates."""
from django.test import TestCase
from django.urls import reverse

from accounts.models import UserProfile
from category.models import Category
from orders.models import ReturnRequest
from staff.tests import make_order
from store.models import Product
from store.templatetags.money import inr
from store.tests import make_product, make_user


class InrFilterTests(TestCase):
    def test_indian_grouping(self):
        self.assertEqual(inr(0), '₹0')
        self.assertEqual(inr(999), '₹999')
        self.assertEqual(inr(1000), '₹1,000')
        self.assertEqual(inr(123456), '₹1,23,456')
        self.assertEqual(inr(12345678.4), '₹1,23,45,678')
        self.assertEqual(inr('1999.50'), '₹2,000')
        self.assertEqual(inr(-1500), '-₹1,500')

    def test_bad_values_give_empty_text(self):
        self.assertEqual(inr(None), '')
        self.assertEqual(inr('abc'), '')


class PageRenderTests(TestCase):
    def setUp(self):
        self.cat = Category.objects.create(category_name='Jeans', slug='jeans')
        self.product = make_product('Slim Jeans', 4999, self.cat)  # no image on purpose
        self.user = make_user()

    def test_public_pages_render_without_product_images(self):
        for url in [reverse('home'), reverse('store'), self.cat.get_url(), self.product.get_url(), reverse('cart')]:
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, url)
        self.assertContains(self.client.get(reverse('store')), 'Slim Jeans')
        self.assertContains(self.client.get(self.product.get_url()), '₹4,999')

    def test_demo_bar_follows_setting(self):
        self.assertContains(self.client.get(reverse('home')), 'No real money is taken')
        with self.settings(DEMO_MODE=False):
            self.assertNotContains(self.client.get(reverse('home')), 'No real money is taken')

    def test_unknown_page_uses_custom_404(self):
        r = self.client.get('/no-such-page-here/')
        self.assertEqual(r.status_code, 404)

    def test_auth_pages_render(self):
        for name in ['login', 'register', 'forgotPassword']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_cart_checkout_and_payment_show_rupees_and_conversion(self):
        self.client.force_login(self.user)
        self.client.post(reverse('add_cart', args=[self.product.id]), {})
        cart = self.client.get(reverse('cart'))
        self.assertContains(cart, '₹4,999')
        self.assertContains(cart, 'Coupon code')
        self.assertEqual(self.client.get(reverse('checkout')).status_code, 200)
        r = self.client.post(reverse('place_order'), {
            'first_name': 'A', 'last_name': 'B', 'phone': '9999999999', 'email': 'a@b.co', 'address_line_1': 'x',
            'country': 'India', 'state': 'UP', 'city': 'Noida'})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'does not accept Indian rupees')
        self.assertContains(r, 'We do not accept real money')
        self.assertContains(r, r.context['paypal_amount'])
        self.assertContains(r, 'paypal-button-container')

    def test_wishlist_page(self):
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse('wishlist')), 'Nothing saved yet')
        self.client.post(reverse('wishlist_toggle', args=[self.product.id]))
        self.assertContains(self.client.get(reverse('wishlist')), 'Slim Jeans')

    def test_account_pages_render(self):
        self.client.force_login(self.user)
        UserProfile.objects.create(user=self.user)
        make_order(self.user, self.product)
        for name in ['dashboard', 'my_orders', 'edit_profile', 'change_password']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)


class OrderDetailTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(category_name='Jeans', slug='jeans')
        self.product = make_product('Slim Jeans', 4999, cat)
        self.user = make_user()
        self.client.force_login(self.user)

    def test_tracker_and_tracking_number(self):
        o, _ = make_order(self.user, self.product, status='Shipped')
        o.tracking_number = 'GKT123'
        o.save()
        r = self.client.get(reverse('order_detail', args=[o.order_number]))
        self.assertContains(r, 'Out for delivery')
        self.assertContains(r, 'GKT123')
        self.assertNotContains(r, 'Request return')

    def test_return_form_shows_when_delivered(self):
        o, op = make_order(self.user, self.product, status='Completed')
        from django.utils import timezone
        o.delivered_at = timezone.now()
        o.save()
        r = self.client.get(reverse('order_detail', args=[o.order_number]))
        self.assertContains(r, 'Request return')
        self.assertContains(r, reverse('request_return', args=[op.id]))

    def test_open_return_shows_status_instead_of_form(self):
        from django.utils import timezone
        o, op = make_order(self.user, self.product, status='Completed')
        o.delivered_at = timezone.now()
        o.save()
        ReturnRequest.objects.create(order=o, order_product=op, user=self.user, reason='Too big')
        r = self.client.get(reverse('order_detail', args=[o.order_number]))
        self.assertContains(r, 'Requested')
        self.assertNotContains(r, 'Request return')

    def test_cancelled_order(self):
        o, _ = make_order(self.user, self.product, status='Cancelled')
        self.assertContains(self.client.get(reverse('order_detail', args=[o.order_number])), 'This order was cancelled')

    def test_order_complete_page(self):
        o, _ = make_order(self.user, self.product)
        r = self.client.get(reverse('order_complete'), {'order_number': o.order_number, 'payment_id': 'PAY-1'})
        self.assertContains(r, 'Payment received')
        self.assertContains(r, 'Charged by PayPal')
