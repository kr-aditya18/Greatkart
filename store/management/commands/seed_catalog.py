import urllib.request

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from accounts.models import Account
from category.models import Category
from store import seed_data as seed
from store.models import Product, ProductGallery, ReviewRating, Variation

UA = {'User-Agent': 'greatkart-seed/1.0'}


def fetch(photo_id):
    url = f'https://images.unsplash.com/{photo_id}?auto=format&fit=crop&w=1200&q=80'
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read()


class Command(BaseCommand):
    help = "Add a men's fashion starter catalogue (categories, products, sizes, colours, photos, sample reviews). Safe to run again."

    def add_arguments(self, parser):
        parser.add_argument('--no-images', action='store_true', help='Skip downloading photos from Unsplash.')

    def handle(self, *args, **opts):
        cats = {}
        for slug, name, desc in seed.CATEGORIES:
            cat = Category.objects.filter(slug=slug).first() or Category.objects.filter(category_name=name).first()
            if not cat:
                cat = Category.objects.create(slug=slug, category_name=name, description=desc)
            cats[slug] = cat

        reviewers = []
        for i, name in enumerate(seed.REVIEWERS):
            email = f'sample.buyer{i + 1}@greatkart.example'
            acc = Account.objects.filter(email=email).first()
            if not acc:
                first, last = name.split(' ')[0], name.split(' ')[1]
                acc = Account.objects.create_user(first_name=first, last_name=last, username=f'samplebuyer{i + 1}', email=email, password=None)
                acc.is_active = False  # sample reviewers cannot sign in
                acc.save()
            reviewers.append(acc)

        made = skipped_images = 0
        for n, (name, cat, price, colours, sizes, desc, photos) in enumerate(seed.PRODUCTS):
            product, created = Product.objects.get_or_create(
                slug=slugify(name),
                defaults={'product_name': name, 'description': desc, 'price': price, 'stock': 12 + (n * 5) % 30, 'category': cats[cat]})
            if not created:
                continue
            made += 1
            for category, values in (('color', colours), ('size', sizes)):
                for v in values:
                    Variation.objects.get_or_create(product=product, variation_category=category, variation_value=v)
            if not opts['no_images']:
                for i, pid in enumerate(photos):
                    try:
                        data = fetch(pid)
                    except Exception as exc:  # network blocked, photo removed, and so on
                        skipped_images += 1
                        self.stderr.write(f'  could not download {pid}: {exc}')
                        continue
                    file_name = f'{slugify(name)}-{i + 1}.jpg'
                    if i == 0:
                        product.images.save(file_name, ContentFile(data), save=True)
                    else:
                        gal = ProductGallery(product=product)
                        gal.image.save(file_name, ContentFile(data), save=True)
            if not product.images:
                # The model needs an image file. Leave an empty name so the staff console shows a gap to fill.
                product.images = ''
                product.save()
            for k in range(3):
                title, text = seed.REVIEW_TEXT[(n + k) % len(seed.REVIEW_TEXT)]
                ReviewRating.objects.get_or_create(
                    product=product, user=reviewers[(n + k) % len(reviewers)],
                    defaults={'subject': title, 'review': text, 'rating': [5, 4.5, 4][(n + k) % 3], 'status': True})
        self.stdout.write(self.style.SUCCESS(
            f'Done. {made} new products, {len(seed.CATEGORIES)} categories.'
            + (f' {skipped_images} photos could not be downloaded.' if skipped_images else '')))
