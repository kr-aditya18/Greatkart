from django.test import TestCase
from django.urls import reverse

from accounts.models import Account
from category.models import Category
from .models import Product, Variation, ReviewRating, Wishlist


def make_user(n=1, active=True):
    user = Account.objects.create_user(
        first_name='Test', last_name=f'User{n}', username=f'user{n}', email=f'user{n}@example.com', password='pass12345'
    )
    user.is_active = active
    user.save()
    return user


def make_product(name, price, category, stock=5, **kw):
    return Product.objects.create(
        product_name=name, slug=name.lower().replace(' ', '-'), price=price,
        images='photos/products/x.jpg', stock=stock, category=category, **kw
    )


class CatalogMixin:
    def setUp(self):
        self.jeans_cat = Category.objects.create(category_name='Jeans', slug='jeans')
        self.shoes_cat = Category.objects.create(category_name='Shoes', slug='shoes')
        self.cheap = make_product('Cheap Jeans', 500, self.jeans_cat)
        self.mid = make_product('Mid Jeans', 1500, self.jeans_cat)
        self.dear = make_product('Dear Shoes', 9000, self.shoes_cat)
        self.hidden = make_product('Hidden Tee', 100, self.jeans_cat, is_available=False)
        Variation.objects.create(product=self.cheap, variation_category='size', variation_value='32')
        Variation.objects.create(product=self.mid, variation_category='size', variation_value='M')
        Variation.objects.create(product=self.dear, variation_category='size', variation_value='9')
        Variation.objects.create(product=self.dear, variation_category='size', variation_value='10', is_active=False)


class StoreListingTests(CatalogMixin, TestCase):
    def names(self, response):
        return [p.product_name for p in response.context['products']]

    def test_store_lists_only_available_products(self):
        r = self.client.get(reverse('store'))
        self.assertEqual(r.status_code, 200)
        self.assertNotIn('Hidden Tee', self.names(r))
        self.assertEqual(r.context['product_count'], 3)

    def test_category_page_filters_by_category(self):
        r = self.client.get(reverse('products_by_category', args=['shoes']))
        self.assertEqual(self.names(r), ['Dear Shoes'])
        self.assertEqual(r.context['current_category'], self.shoes_cat)

    def test_sort_price_low_and_high(self):
        low = self.client.get(reverse('store'), {'sort': 'price_low'})
        high = self.client.get(reverse('store'), {'sort': 'price_high'})
        self.assertEqual(self.names(low), ['Cheap Jeans', 'Mid Jeans', 'Dear Shoes'])
        self.assertEqual(self.names(high), ['Dear Shoes', 'Mid Jeans', 'Cheap Jeans'])

    def test_sort_by_rating(self):
        user = make_user()
        ReviewRating.objects.create(product=self.mid, user=user, rating=5, subject='a')
        ReviewRating.objects.create(product=self.cheap, user=user, rating=2, subject='b')
        r = self.client.get(reverse('store'), {'sort': 'rating'})
        self.assertEqual(self.names(r)[:2], ['Mid Jeans', 'Cheap Jeans'])

    def test_unknown_sort_falls_back_to_newest(self):
        r = self.client.get(reverse('store'), {'sort': 'nonsense'})
        self.assertEqual(r.context['sort'], 'newest')
        self.assertEqual(r.status_code, 200)

    def test_price_range_filter(self):
        r = self.client.get(reverse('store'), {'min': 1000, 'max': 5000})
        self.assertEqual(self.names(r), ['Mid Jeans'])
        self.assertTrue(r.context['filters_active'])

    def test_bad_price_values_are_ignored(self):
        r = self.client.get(reverse('store'), {'min': 'abc', 'max': '-4'})
        self.assertEqual(r.context['product_count'], 3)
        self.assertFalse(r.context['filters_active'])

    def test_size_filter_uses_active_sizes_only(self):
        r = self.client.get(reverse('store'), {'size': ['32', 'm']})
        self.assertCountEqual(self.names(r), ['Cheap Jeans', 'Mid Jeans'])
        r = self.client.get(reverse('store'), {'size': '10'})  # inactive variation
        self.assertEqual(self.names(r), [])

    def test_size_options_in_context(self):
        r = self.client.get(reverse('store'))
        self.assertEqual(r.context['size_options'], ['M', '9', '32'])
        self.assertIn('32', r.context['size_options'])
        self.assertNotIn('10', r.context['size_options'])

    def test_pagination_keeps_filters_in_query_string(self):
        for i in range(10):
            make_product(f'Extra {i}', 200 + i, self.jeans_cat)
        r = self.client.get(reverse('store'), {'sort': 'price_low', 'page': 2})
        self.assertEqual(r.context['products'].number, 2)
        self.assertEqual(r.context['query_string'], 'sort=price_low')

    def test_search_finds_by_name_and_description(self):
        r = self.client.get(reverse('search'), {'keyword': 'shoes'})
        self.assertEqual(self.names(r), ['Dear Shoes'])
        self.assertEqual(r.context['keyword'], 'shoes')

    def test_search_without_keyword_does_not_crash(self):
        r = self.client.get(reverse('search'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['product_count'], 0)

    def test_search_applies_sort_and_price(self):
        r = self.client.get(reverse('search'), {'keyword': 'jeans', 'sort': 'price_high', 'max': 1000})
        self.assertEqual(self.names(r), ['Cheap Jeans'])


class WishlistTests(CatalogMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.user = make_user()

    def toggle(self, product, **extra):
        return self.client.post(reverse('wishlist_toggle', args=[product.id]), **extra)

    def test_toggle_requires_post(self):
        self.client.force_login(self.user)
        r = self.client.get(reverse('wishlist_toggle', args=[self.mid.id]))
        self.assertEqual(r.status_code, 405)

    def test_anonymous_is_sent_to_login(self):
        r = self.toggle(self.mid)
        self.assertRedirects(r, reverse('login'), fetch_redirect_response=False)
        self.assertEqual(Wishlist.objects.count(), 0)

    def test_anonymous_ajax_gets_401_with_login_url(self):
        r = self.toggle(self.mid, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(r.status_code, 401)
        self.assertEqual(r.json()['login_url'], reverse('login'))

    def test_toggle_adds_then_removes(self):
        self.client.force_login(self.user)
        r = self.toggle(self.mid, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(r.json(), {'in_wishlist': True, 'count': 1})
        r = self.toggle(self.mid, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(r.json(), {'in_wishlist': False, 'count': 0})
        self.assertEqual(Wishlist.objects.count(), 0)

    def test_toggle_unavailable_product_is_404(self):
        self.client.force_login(self.user)
        self.assertEqual(self.toggle(self.hidden).status_code, 404)

    def test_toggle_redirects_back_only_to_own_host(self):
        self.client.force_login(self.user)
        r = self.toggle(self.mid, HTTP_REFERER='http://testserver/store/')
        self.assertEqual(r.url, 'http://testserver/store/')
        r = self.toggle(self.mid, HTTP_REFERER='http://evil.example/steal')
        self.assertRedirects(r, reverse('wishlist'), fetch_redirect_response=False)

    def test_wishlist_page_lists_my_items_only(self):
        other = make_user(2)
        Wishlist.objects.create(user=self.user, product=self.mid)
        Wishlist.objects.create(user=other, product=self.dear)
        self.client.force_login(self.user)
        r = self.client.get(reverse('wishlist'))
        self.assertEqual([i.product for i in r.context['items']], [self.mid])

    def test_wishlist_page_needs_login(self):
        r = self.client.get(reverse('wishlist'))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse('login'), r.url)

    def test_context_processor_exposes_saved_ids(self):
        Wishlist.objects.create(user=self.user, product=self.mid)
        self.client.force_login(self.user)
        r = self.client.get(reverse('store'))
        self.assertEqual(r.context['wishlist_ids'], {self.mid.id})
        self.assertEqual(r.context['wishlist_count'], 1)

    def test_same_product_cannot_be_saved_twice(self):
        from django.db import IntegrityError, transaction
        Wishlist.objects.create(user=self.user, product=self.mid)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Wishlist.objects.create(user=self.user, product=self.mid)
