from django.urls import path
from . import views
app_name = "shop"
urlpatterns = [
    path("cart/", views.cart, name="cart"),
    path("checkout/", views.checkout, name="checkout"),
    path("payment/callback/", views.callback, name="callback"),
    path("payment/webhook/", views.webhook, name="webhook"),
    path("track-order/", views.track, name="track"),
    path("my-orders/", views.my_orders, name="orders"),
    path("help/", views.info, name="info"),
]
