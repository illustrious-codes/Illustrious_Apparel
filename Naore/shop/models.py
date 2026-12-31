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

class ProductOptions(models.Model):
    product = models.OneToOneField("core.Product", on_delete=models.CASCADE, related_name="options")
    sizes = models.CharField(max_length=300, blank=True, help_text="Separate with commas, e.g. 41, 42, 43 or S, M, L")
    colours = models.CharField(max_length=300, blank=True, help_text="e.g. Black, White, Red. For unusual colours add a code: Wine:#722f37")

    class Meta:
        verbose_name_plural = "Sizes and colours"

    def size_list(self):
        return [x.strip() for x in self.sizes.split(",") if x.strip()]

    def colour_list(self):
        pairs = (x.partition(":") for x in self.colours.split(",") if x.strip())
        return [(n.strip(), c.strip() or n.strip().replace(" ", "").lower()) for n, _, c in pairs]
