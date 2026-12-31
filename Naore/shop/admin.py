from django.contrib import admin
from .models import Order

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("reference", "name", "phone", "state", "total", "status", "created")
    list_editable = ("status",)
    list_filter = ("status", "state")
    search_fields = ("reference", "email", "phone")
