from django.contrib import admin
from .models import Payment, Order, OrderProduct, ReturnRequest
# Register your models here.


class OrderProductInline(admin.TabularInline):
    model = OrderProduct
    readonly_fields = ('payment', 'user', 'product', 'quantity', 'product_price', 'ordered')
    extra = 0

class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'full_name', 'phone', 'email', 'city', 'order_total', 'tax', 'discount', 'coupon_code', 'status', 'tracking_number', 'is_ordered', 'created_at']
    list_filter = ['status', 'is_ordered']
    search_fields = ['order_number', 'first_name', 'last_name', 'phone', 'email']
    list_per_page = 20
    inlines = [OrderProductInline]

admin.site.register(Payment)
admin.site.register(Order, OrderAdmin)
admin.site.register(OrderProduct)

class ReturnRequestAdmin(admin.ModelAdmin):
    list_display = ('code', 'order', 'reason', 'refund_amount', 'status', 'created_at')
    list_filter = ('status',)

admin.site.register(ReturnRequest, ReturnRequestAdmin)
