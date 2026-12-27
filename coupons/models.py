from django.db import models


class Coupon(models.Model):
    PERCENT = "percent"
    FLAT = "flat"
    DISCOUNT_TYPES = (
        (PERCENT, "Percent off"),
        (FLAT, "Flat amount off"),
    )

    code = models.CharField(max_length=40, unique=True, help_text="Customers type this at the cart. Not case sensitive.")
    description = models.CharField(max_length=120, blank=True)
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPES, default=PERCENT)
    value = models.PositiveIntegerField(help_text="Percent (1-100) or flat amount in the shop currency.")
    max_discount = models.PositiveIntegerField(null=True, blank=True, help_text="Cap for percent coupons. Leave empty for no cap.")
    min_order = models.PositiveIntegerField(default=0, help_text="Smallest cart subtotal the coupon works on.")
    valid_from = models.DateTimeField(null=True, blank=True)
    valid_to = models.DateTimeField(null=True, blank=True)
    usage_limit = models.PositiveIntegerField(null=True, blank=True, help_text="Total number of orders it can be used on. Leave empty for unlimited.")
    used_count = models.PositiveIntegerField(default=0, editable=False)
    one_per_user = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.code

    def label(self):
        if self.discount_type == self.PERCENT:
            return f"{self.value}% off"
        return f"{self.value} off"
