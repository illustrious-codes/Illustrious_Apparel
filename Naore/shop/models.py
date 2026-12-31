from django.conf import settings
from django.db import models

class Order(models.Model):
    STATUS = [(s, s.title()) for s in ("pending", "paid", "processing", "shipped", "delivered", "cancelled")]
    reference = models.CharField(max_length=30, unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address = models.TextField()
    state = models.CharField(max_length=30)
    items = models.JSONField()
    delivery_fee = models.DecimalField(max_digits=12, decimal_places=2)
    total = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=12, choices=STATUS, default="pending")
    created = models.DateTimeField(auto_now_add=True)
