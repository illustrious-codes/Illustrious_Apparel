from django.contrib import admin
from .models import Order

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("reference", "name", "phone", "state", "total", "status", "created")
    list_editable = ("status",)
    list_filter = ("status", "state")
    search_fields = ("reference", "email", "phone")


# Show sizes and colours on the product's own admin page
from core.models import Product
from .models import ProductOptions

class OptionsInline(admin.StackedInline):
    model = ProductOptions

if admin.site.is_registered(Product):
    Base = type(admin.site._registry[Product])
    admin.site.unregister(Product)
    admin.site.register(Product, type("ProductWithOptions", (Base,), {"inlines": [*Base.inlines, OptionsInline]}))
