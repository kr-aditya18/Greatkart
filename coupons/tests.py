from datetime import timedelta

from django.test import TestCase, RequestFactory
from django.urls import reverse
from django.utils import timezone

from carts.models import CartItem
from category.models import Category
from store.models import Product
from store.tests import make_user, make_product
from orders.models import Order
from .models import Coupon
from .utils import validate_coupon, discount_for, cart_totals, SESSION_KEY


class CouponRuleTests(TestCase):
    def make(self, **kw):
        data = dict(code='SAVE10', discount_type='percent', value=10)
        data.update(kw)
        return Coupon.objects.create(**data)

    def test_code_is_stored_upper_case(self):
        self.assertEqual(self.make(code=' save10 ').code, 'SAVE10')

    def test_unknown_code(self):
        coupon, err = validate_coupon('NOPE', 1000)
        self.assertIsNone(coupon)
        self.assertIn('does not exist', err)

    def test_blank_code(self):
        self.assertIsNotNone(validate_coupon('  ', 1000)[1])

    def test_lookup_ignores_case(self):
        self.make()
        self.assertIsNotNone(validate_coupon('save10', 1000)[0])

    def test_inactive(self):
        self.make(is_active=False)
        self.assertIn('not active', validate_coupon('SAVE10', 1000)[1])

    def test_not_started_and_expired(self):
        now = timezone.now()
        self.make(code='LATER', valid_from=now + timedelta(days=1))
        self.make(code='OLD', valid_to=now - timedelta(days=1))
        self.assertIn('not valid yet', validate_coupon('LATER', 1000)[1])
        self.assertIn('expired', validate_coupon('OLD', 1000)[1])

    def test_usage_limit(self):
        c = self.make(usage_limit=2)
        Coupon.objects.filter(pk=c.pk).update(used_count=2)
        self.assertIn('fully used', validate_coupon('SAVE10', 1000)[1])

    def test_min_order(self):
        self.make(min_order=1000)
        self.assertIn('100 more', validate_coupon('SAVE10', 900)[1])
        self.assertIsNotNone(validate_coupon('SAVE10', 1000)[0])

    def test_percent_flat_and_cap(self):
        pct = self.make(code='P', value=20)
        capped = self.make(code='C', value=50, max_discount=100)
        flat = self.make(code='F', discount_type='flat', value=300)
        self.assertEqual(discount_for(pct, 1000), 200)
        self.assertEqual(discount_for(capped, 1000), 100)
        self.assertEqual(discount_for(flat, 1000), 300)
        self.assertEqual(discount_for(flat, 200), 200)  # never more than the cart

    def test_one_per_user(self):
        user = make_user()
        self.make()
        Order.objects.create(user=user, order_number='1', first_name='a', last_name='b', phone='1', email='a@b.c',
                             address_line_1='x', country='c', state='s', city='c', order_total=1, tax=0,
                             is_ordered=True, coupon_code='SAVE10')
        self.assertIn('already used', validate_coupon('SAVE10', 1000, user)[1])
        other = make_user(2)
        self.assertIsNotNone(validate_coupon('SAVE10', 1000, other)[0])


class CartCouponTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(category_name='Jeans', slug='jeans')
        self.product = make_product('Jeans One', 1000, cat)
        self.user = make_user()
        self.client.force_login(self.user)
        CartItem.objects.create(user=self.user, product=self.product, quantity=2)  # subtotal 2000
        self.coupon = Coupon.objects.create(code='SAVE10', discount_type='percent', value=10)

    def test_apply_coupon_changes_cart_totals(self):
        r = self.client.post(reverse('apply_coupon'), {'code': 'save10'}, follow=True)
        self.assertEqual(self.client.session[SESSION_KEY], 'SAVE10')
        ctx = r.context
        self.assertEqual(ctx['total'], 2000)
        self.assertEqual(ctx['discount'], 200)
        self.assertEqual(ctx['discounted_total'], 1800)
        self.assertEqual(ctx['tax'], 36)          # 2% of 1800
        self.assertEqual(ctx['grand_total'], 1836)

    def test_bad_code_shows_message_and_keeps_totals(self):
        r = self.client.post(reverse('apply_coupon'), {'code': 'WRONG'}, follow=True)
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertEqual(r.context['grand_total'], 2040)
        self.assertIn('does not exist', ' '.join(str(m) for m in r.context['messages']))

    def test_remove_coupon(self):
        self.client.post(reverse('apply_coupon'), {'code': 'SAVE10'})
        r = self.client.post(reverse('remove_coupon'), follow=True)
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertEqual(r.context['discount'], 0)

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get(reverse('apply_coupon')).status_code, 405)

    def test_next_must_stay_on_this_site(self):
        r = self.client.post(reverse('apply_coupon'), {'code': 'SAVE10', 'next': '/cart/checkout/'})
        self.assertRedirects(r, '/cart/checkout/', fetch_redirect_response=False)
        r = self.client.post(reverse('apply_coupon'), {'code': 'SAVE10', 'next': 'https://evil.example/'})
        self.assertRedirects(r, reverse('cart'), fetch_redirect_response=False)

    def test_coupon_that_stops_being_valid_is_dropped(self):
        self.client.post(reverse('apply_coupon'), {'code': 'SAVE10'})
        Coupon.objects.filter(pk=self.coupon.pk).update(is_active=False)
        r = self.client.get(reverse('cart'))
        self.assertEqual(r.context['discount'], 0)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_anonymous_cart_can_use_a_coupon(self):
        from django.test import Client
        guest = Client()
        guest.get(reverse('store'))  # starts a session
        guest.post(reverse('add_cart', args=[self.product.id]))
        r = guest.post(reverse('apply_coupon'), {'code': 'SAVE10'}, follow=True)
        self.assertEqual(r.context['discount'], 100)

    def test_checkout_page_shows_discounted_totals(self):
        self.client.post(reverse('apply_coupon'), {'code': 'SAVE10'})
        r = self.client.get(reverse('checkout'))
        self.assertEqual(r.context['grand_total'], 1836)

    def test_cart_totals_without_coupon_match_old_behaviour(self):
        request = RequestFactory().get('/')
        request.session = {}
        t = cart_totals(request, 500)
        self.assertEqual((t['discount'], t['tax'], t['grand_total']), (0, 10, 510))
