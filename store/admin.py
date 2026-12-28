from django.contrib import admin
from .models import Product, Variation, ReviewRating, ReviewImage, ProductGallery, Wishlist
import admin_thumbnails

@admin_thumbnails.thumbnail('image')
class ProductGalleryInline(admin.TabularInline):
    model = ProductGallery
    extra = 1

class ProductAdmin(admin.ModelAdmin):
    list_display = ('product_name', 'price', 'stock', 'category', 'modified_date', 'is_available')
    prepopulated_fields = {'slug': ('product_name',)}
    inlines = [ProductGalleryInline]

class VariationAdmin(admin.ModelAdmin):
    list_display = ('product', 'variation_category', 'variation_value', 'is_active')
    list_editable = ('is_active',)
    list_filter = ('product', 'variation_category', 'variation_value')

admin.site.register(Product, ProductAdmin)
admin.site.register(Variation, VariationAdmin)
class ReviewImageInline(admin.TabularInline):
    model = ReviewImage
    extra = 0

class ReviewRatingAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'subject', 'status', 'created_at')
    list_filter = ('status', 'rating')
    inlines = [ReviewImageInline]

admin.site.register(ReviewRating, ReviewRatingAdmin)
admin.site.register(ProductGallery)

class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'created_at')
    search_fields = ('user__email', 'product__product_name')

admin.site.register(Wishlist, WishlistAdmin)
