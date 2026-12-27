from django import forms
from django.utils.text import slugify

from store.models import Product, ProductGallery, Variation


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        files = data if isinstance(data, (list, tuple)) else [data]
        cleaned = [super(MultipleImageField, self).clean(f, initial) for f in files if f]
        return cleaned


def _split(text):
    seen, out = set(), []
    for part in (text or '').split(','):
        part = part.strip()
        if part and part.lower() not in seen:
            seen.add(part.lower())
            out.append(part)
    return out


class ProductForm(forms.ModelForm):
    colours = forms.CharField(label='Colours', help_text='Comma separated, for example Navy, Black', required=False)
    sizes = forms.CharField(label='Sizes', help_text='Comma separated, for example S, M, L, XL or 30, 32, 34', required=False)
    gallery = MultipleImageField(label='More photos', required=False)

    class Meta:
        model = Product
        fields = ['product_name', 'category', 'price', 'stock', 'description', 'images', 'is_available']
        labels = {'product_name': 'Name', 'price': 'Price (\u20b9)', 'images': 'Main photo', 'is_available': 'Show in store'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['description'].widget.attrs['rows'] = 4
        self.fields['images'].required = not (self.instance and self.instance.pk)
        if self.instance and self.instance.pk:
            self.fields['colours'].initial = ', '.join(
                v.variation_value for v in Variation.objects.filter(product=self.instance, variation_category='color', is_active=True))
            self.fields['sizes'].initial = ', '.join(
                v.variation_value for v in Variation.objects.filter(product=self.instance, variation_category='size', is_active=True))

    def clean_price(self):
        price = self.cleaned_data['price']
        if price < 1:
            raise forms.ValidationError('Price must be at least 1.')
        return price

    def clean_stock(self):
        stock = self.cleaned_data['stock']
        if stock < 0:
            raise forms.ValidationError('Stock cannot be negative.')
        return stock

    def _unique_slug(self, name):
        base = slugify(name)[:180] or 'product'
        slug, n = base, 2
        qs = Product.objects.exclude(pk=self.instance.pk)
        while qs.filter(slug=slug).exists():
            slug = f'{base}-{n}'
            n += 1
        return slug

    def save(self, commit=True):
        product = super().save(commit=False)
        if not product.slug:
            product.slug = self._unique_slug(product.product_name)
        product.save()
        for category, key in (('color', 'colours'), ('size', 'sizes')):
            wanted = _split(self.cleaned_data.get(key))
            existing = {v.variation_value.lower(): v for v in Variation.objects.filter(product=product, variation_category=category)}
            for value in wanted:
                v = existing.get(value.lower())
                if v:
                    if not v.is_active:
                        v.is_active = True
                        v.save()
                else:
                    Variation.objects.create(product=product, variation_category=category, variation_value=value)
            for low, v in existing.items():
                if low not in {w.lower() for w in wanted} and v.is_active:
                    v.is_active = False
                    v.save()
        for image in self.cleaned_data.get('gallery') or []:
            ProductGallery.objects.create(product=product, image=image)
        return product
