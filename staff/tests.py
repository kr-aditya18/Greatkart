import io
import shutil
import tempfile
from datetime import timedelta
from decimal import Decimal

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.models import Account
from category.models import Category
from greatkart.currency import to_usd
from orders.models import Order, OrderProduct, Payment, ReturnRequest
from store.models import Product, ReviewImage, ReviewRating, Variation
from store.tests import make_product, make_user


def make_staff():
    u = Account.objects.create_user(first_name='Staff', last_name='Person', username='staff1', email='staff@example.com', password='pass12345')
    u.is_active = True
    u.is_staff = True
    u.save()
    return u


def png(name='p.png'):
    buf = io.BytesIO()
    Image.new('RGB', (4, 4), 'red').save(buf, 'PNG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/png')


def make_order(user, product, status='New', qty=2, total=2040):
    pay = Payment.objects.create(user=user, payment_id='PAY-1', payment_method='PayPal', amount_paid=total, status='COMPLETED', amount_usd=str(to_usd(total)))
    o = Order.objects.create(user=user, payment=pay, order_number='20261227' + str(Order.objects.count() + 1), first_name='A', last_name='B', phone='1', email='a@b.co',
                             address_line_1='x', country='India', state='UP', city='Noida', order_total=total, tax=40, status=status, is_ordered=True)
    op = OrderProduct.objects.create(order=o, payment=pay, user=user, product=product, quantity=qty, product_price=product.price, ordered=True)
    return o, op


class CurrencyTests(TestCase):
    def test_rupees_convert_to_dollars(self):
        self.assertEqual(to_usd(8800), Decimal('100.00'))
        self.assertEqual(to_usd(1000), Decimal('11.36'))

    @override_settings(INR_PER_USD=80)
    def test_rate_comes_from_settings(self):
        self.assertEqual(to_usd(800), Decimal('10.00'))


class DeliveryFlowTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(category_name='Jeans', slug='jeans')
        self.product = make_product('Jeans One', 1000, cat)
        self.user = make_user()

    def test_order_walks_through_every_step(self):
        o, _ = make_order(self.user, self.product)
        seen = [o.status]
        while o.advance():
            seen.append(o.status)
        self.assertEqual(seen, ['New', 'Accepted', 'Shipped', 'Out for delivery', 'Completed'])
        self.assertTrue(o.tracking_number.startswith('GKT'))
        self.assertIsNotNone(o.delivered_at)
        self.assertFalse(o.advance())

    def test_return_window(self):
        o, _ = make_order(self.user, self.product, status='Completed')
        o.delivered_at = timezone.now() - timedelta(days=3)
        o.save()
        self.assertTrue(o.can_return())
        o.delivered_at = timezone.now() - timedelta(days=9)
        o.save()
        self.assertFalse(o.can_return())
        o2, _ = make_order(self.user, self.product, status='Shipped')
        self.assertFalse(o2.can_return())


class CustomerReturnTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(category_name='Jeans', slug='jeans')
        self.product = make_product('Jeans One', 1000, cat)
        self.user = make_user()
        self.client.force_login(self.user)
        self.order, self.op = make_order(self.user, self.product, status='Completed')
        self.order.delivered_at = timezone.now()
        self.order.save()
        self.url = reverse('request_return', args=[self.op.id])

    def test_request_creates_return_with_full_refund_share(self):
        self.client.post(self.url, {'reason': 'Too big'})
        r = ReturnRequest.objects.get()
        self.assertEqual((r.status, r.refund_amount), ('Requested', 2040))

    def test_second_request_for_same_item_is_ignored(self):
        self.client.post(self.url, {'reason': 'Too big'})
        self.client.post(self.url, {'reason': 'Too big again'})
        self.assertEqual(ReturnRequest.objects.count(), 1)

    def test_reason_is_required_and_window_enforced(self):
        self.client.post(self.url, {'reason': ''})
        self.assertEqual(ReturnRequest.objects.count(), 0)
        self.order.delivered_at = timezone.now() - timedelta(days=30)
        self.order.save()
        self.client.post(self.url, {'reason': 'Late'})
        self.assertEqual(ReturnRequest.objects.count(), 0)

    def test_other_customers_cannot_return_my_item(self):
        self.client.force_login(make_user(2))
        r = self.client.post(self.url, {'reason': 'Not mine'})
        self.assertEqual(r.status_code, 404)

    def test_get_is_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)


class StaffAccessTests(TestCase):
    def test_anonymous_and_customers_are_sent_to_staff_login(self):
        for url in ['staff_dashboard', 'staff_products', 'staff_orders', 'staff_returns', 'staff_reviews']:
            r = self.client.get(reverse(url))
            self.assertEqual(r.status_code, 302)
            self.assertIn(reverse('staff_login'), r.url)
        self.client.force_login(make_user())
        self.assertEqual(self.client.get(reverse('staff_dashboard')).status_code, 302)

    def test_staff_login_rejects_customers(self):
        make_user()
        r = self.client.post(reverse('staff_login'), {'email': 'user1@example.com', 'password': 'pass12345'})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'do not match a staff account')

    def test_staff_can_sign_in(self):
        make_staff()
        r = self.client.post(reverse('staff_login'), {'email': 'staff@example.com', 'password': 'pass12345'})
        self.assertRedirects(r, reverse('staff_dashboard'), fetch_redirect_response=False)

    def test_post_actions_need_staff_too(self):
        self.client.force_login(make_user())
        r = self.client.post(reverse('staff_review_delete', args=[1]))
        self.assertEqual(r.status_code, 302)


TMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class StaffConsoleTests(TestCase):
    def setUp(self):
        self.staff = make_staff()
        self.client.force_login(self.staff)
        self.cat = Category.objects.create(category_name='Jeans', slug='jeans')
        self.product = make_product('Jeans One', 1000, self.cat)
        self.cust = make_user()

    def test_every_page_renders(self):
        make_order(self.cust, self.product)
        for name in ['staff_dashboard', 'staff_products', 'staff_orders', 'staff_returns', 'staff_reviews', 'staff_product_add']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertEqual(self.client.get(reverse('staff_product_edit', args=[self.product.pk])).status_code, 200)

    def test_dashboard_numbers(self):
        make_order(self.cust, self.product, total=2040)
        make_order(self.cust, self.product, status='Cancelled', total=500)
        r = self.client.get(reverse('staff_dashboard'))
        self.assertEqual(r.context['revenue'], 2040)
        self.assertEqual(r.context['orders'], 1)
        self.assertEqual(r.context['to_pack'], 1)
        self.assertEqual(len(r.context['series']), 14)

    def test_add_product_with_sizes_colours_and_gallery(self):
        r = self.client.post(reverse('staff_product_add'), {
            'product_name': 'Test Cargo', 'category': self.cat.pk, 'price': 6490, 'stock': 9, 'description': 'Good cargo',
            'colours': 'Olive, Black', 'sizes': '30, 32, 34', 'is_available': 'on', 'images': png(), 'gallery': [png('a.png'), png('b.png')]})
        self.assertRedirects(r, reverse('staff_products'), fetch_redirect_response=False)
        p = Product.objects.get(product_name='Test Cargo')
        self.assertEqual(p.slug, 'test-cargo')
        self.assertEqual(Variation.objects.sizes().filter(product=p).count(), 3)
        self.assertEqual(Variation.objects.colors().filter(product=p).count(), 2)
        self.assertEqual(p.productgallery_set.count(), 2)

    def test_edit_updates_variations_and_rejects_bad_price(self):
        Variation.objects.create(product=self.product, variation_category='size', variation_value='30')
        r = self.client.post(reverse('staff_product_edit', args=[self.product.pk]), {
            'product_name': 'Jeans One', 'category': self.cat.pk, 'price': 0, 'stock': 5, 'description': 'x', 'colours': '', 'sizes': '30', 'is_available': 'on'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Product.objects.get(pk=self.product.pk).price, 1000)
        self.client.post(reverse('staff_product_edit', args=[self.product.pk]), {
            'product_name': 'Jeans One', 'category': self.cat.pk, 'price': 1200, 'stock': 5, 'description': 'x', 'colours': '', 'sizes': '32, 34', 'is_available': 'on'})
        sizes = set(Variation.objects.sizes().filter(product=self.product).values_list('variation_value', flat=True))
        self.assertEqual(sizes, {'32', '34'})
        self.assertEqual(Product.objects.get(pk=self.product.pk).price, 1200)

    def test_delete_product_without_orders_removes_it_but_with_orders_hides_it(self):
        other = make_product('Other Jeans', 900, self.cat)
        self.client.post(reverse('staff_product_delete', args=[other.pk]))
        self.assertFalse(Product.objects.filter(pk=other.pk).exists())
        make_order(self.cust, self.product)
        self.client.post(reverse('staff_product_delete', args=[self.product.pk]))
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_available)

    def test_advance_order_and_tracking_number(self):
        o, _ = make_order(self.cust, self.product)
        self.client.post(reverse('staff_order_advance', args=[o.order_number]))
        self.client.post(reverse('staff_order_advance', args=[o.order_number]), {'tracking_number': 'AWB123'})
        o.refresh_from_db()
        self.assertEqual((o.status, o.tracking_number), ('Shipped', 'AWB123'))

    def test_order_tabs_filter(self):
        make_order(self.cust, self.product, status='New')
        make_order(self.cust, self.product, status='Completed')
        self.assertEqual(len(self.client.get(reverse('staff_orders') + '?tab=pack').context['page']), 1)
        self.assertEqual(len(self.client.get(reverse('staff_orders') + '?tab=done').context['page']), 1)
        self.assertEqual(self.client.get(reverse('staff_orders') + '?tab=all').context['counts']['all'], 2)

    def test_return_goes_through_to_refund(self):
        o, op = make_order(self.cust, self.product, status='Completed')
        ret = ReturnRequest.objects.create(order=o, order_product=op, user=self.cust, reason='Size', refund_amount=2040)
        url = reverse('staff_return_action', args=[ret.pk])
        for expected in ['Approved', 'Picked up', 'Refunded']:
            self.client.post(url, {'action': 'advance'})
            ret.refresh_from_db()
            self.assertEqual(ret.status, expected)
        self.client.post(url, {'action': 'advance'})
        ret.refresh_from_db()
        self.assertEqual(ret.status, 'Refunded')
        self.assertEqual(ret.refund_usd(), Decimal('23.18'))

    def test_only_requested_returns_can_be_rejected(self):
        o, op = make_order(self.cust, self.product, status='Completed')
        ret = ReturnRequest.objects.create(order=o, order_product=op, user=self.cust, reason='Size', refund_amount=100, status='Approved')
        self.client.post(reverse('staff_return_action', args=[ret.pk]), {'action': 'reject'})
        ret.refresh_from_db()
        self.assertEqual(ret.status, 'Approved')

    def test_hide_and_delete_review(self):
        rv = ReviewRating.objects.create(product=self.product, user=self.cust, subject='s', review='r', rating=4)
        self.client.post(reverse('staff_review_toggle', args=[rv.pk]))
        rv.refresh_from_db()
        self.assertFalse(rv.status)
        self.assertEqual(self.product.countReview(), 0)
        self.client.post(reverse('staff_review_delete', args=[rv.pk]))
        self.assertFalse(ReviewRating.objects.exists())


@override_settings(MEDIA_ROOT=TMP_MEDIA)
class ReviewPhotoTests(TestCase):
    def setUp(self):
        cat = Category.objects.create(category_name='Jeans', slug='jeans')
        self.product = make_product('Jeans One', 1000, cat)
        self.user = make_user()
        self.client.force_login(self.user)
        self.url = reverse('submit_review', args=[self.product.id])
        self.data = {'subject': 'Nice', 'review': 'Fits well', 'rating': '4.5'}

    def test_only_buyers_can_review(self):
        self.client.post(self.url, self.data)
        self.assertFalse(ReviewRating.objects.exists())

    def test_buyer_review_with_photos(self):
        make_order(self.user, self.product)
        bad = SimpleUploadedFile('x.txt', b'not an image', content_type='text/plain')
        self.client.post(self.url, dict(self.data, images=[png('a.png'), png('b.png'), bad]))
        rv = ReviewRating.objects.get()
        self.assertEqual((rv.rating, ReviewImage.objects.filter(review=rv).count()), (4.5, 2))

    def test_invalid_review_is_not_saved(self):
        make_order(self.user, self.product)
        self.client.post(self.url, {'subject': '', 'review': ''})
        self.assertFalse(ReviewRating.objects.exists())


class SeedCommandTests(TestCase):
    def test_seed_without_images_is_repeatable(self):
        call_command('seed_catalog', '--no-images', verbosity=0)
        first = Product.objects.count()
        self.assertEqual(first, 27)
        self.assertEqual(Category.objects.count(), 9)
        self.assertTrue(Variation.objects.sizes().filter(product__product_name='Slim Selvedge Jean', variation_value='32').exists())
        self.assertEqual(ReviewRating.objects.filter(product__product_name='Slim Selvedge Jean').count(), 3)
        call_command('seed_catalog', '--no-images', verbosity=0)
        self.assertEqual(Product.objects.count(), first)


def tearDownModule():
    shutil.rmtree(TMP_MEDIA, ignore_errors=True)
