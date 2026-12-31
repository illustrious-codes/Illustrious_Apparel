import hashlib, hmac, json, secrets
import requests
from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.core.mail import send_mail
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from core.models import Product
from .delivery import STATES, rate
from .models import Order

API = "https://api.paystack.co/transaction/"

def auth():
    return {"Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY.strip()}"}

def cart_items(request):
    items = []
    for key, row in request.session.get("cart_data_obj", {}).items():
        p = Product.objects.filter(id=key.split("-")[0]).first()
        if p:
            qty = max(1, int(row.get("qty") or 1))
            items.append({"key": key, "title": row.get("title") or p.title, "qty": qty, "price": str(p.price), "total": str(p.price * qty)})
    return items

def stock(product):
    """Units left, or None if the stock field is not a number."""
    value = str(product.stock_count or "").strip()
    return int(value) if value.isdigit() else None

def shortages(items):
    wanted = {}
    for i in items:
        pid = i["key"].split("-")[0]
        wanted[pid] = wanted.get(pid, 0) + i["qty"]
    return [f"{p.title}: only {stock(p)} left" for p in Product.objects.filter(id__in=wanted)
            if stock(p) is not None and wanted[str(p.id)] > stock(p)]

def reduce_stock(order):
    for i in order.items:
        with transaction.atomic():
            p = Product.objects.select_for_update().filter(id=i["key"].split("-")[0]).first() if i.get("key") else None
            if p and stock(p) is not None:
                Product.objects.filter(pk=p.pk).update(stock_count=str(max(0, stock(p) - i["qty"])))

def cart(request):
    if request.method == "POST":
        data = request.session.get("cart_data_obj", {})
        data.pop(request.POST.get("key", ""), None)
        request.session["cart_data_obj"] = data
        return redirect("shop:cart")
    items = cart_items(request)
    return render(request, "shop/cart.html", {"items": items, "subtotal": sum(float(i["total"]) for i in items)})

def checkout(request):
    items = cart_items(request)
    if not items:
        messages.warning(request, "Your cart is empty")
        return redirect("core:index")
    short = shortages(items)
    if short:
        for line in short:
            messages.error(request, line)
        return redirect("shop:cart")
    subtotal = sum(float(i["total"]) for i in items)
    if request.method == "POST":
        data = {f: request.POST.get(f, "").strip() for f in ("name", "email", "phone", "address", "state")}
        if not all(data.values()) or data["state"] not in STATES:
            messages.error(request, "Please fill in every field.")
        else:
            fee = rate(data["state"])[0]
            order = Order.objects.create(
                reference="IA-" + secrets.token_hex(6), items=items, delivery_fee=fee,
                total=round(subtotal + fee, 2),
                user=request.user if request.user.is_authenticated else None, **data)
            reply = None
            try:
                reply = requests.post(API + "initialize", headers=auth(), timeout=20, json={
                    "email": order.email, "amount": int(round(order.total * 100)), "currency": "NGN",
                    "reference": order.reference,
                    "callback_url": request.build_absolute_uri(reverse("shop:callback")),
                }).json()
                return redirect(reply["data"]["authorization_url"])
            except (requests.RequestException, ValueError, KeyError, TypeError) as e:
                print("PAYSTACK ERROR:", repr(e), reply, flush=True)
                why = (reply or {}).get("message") if isinstance(reply, dict) else None
                why = why or type(e).__name__
                if not settings.PAYSTACK_SECRET_KEY:
                    why = "PAYSTACK_SECRET_KEY is missing from .env"
                messages.error(request, "Payment could not start. Please try again."
                               + (f" (Reason: {why})" if settings.DEBUG else ""))
    states = [(s, *rate(s)) for s in STATES]
    return render(request, "shop/checkout.html", {"items": items, "subtotal": subtotal, "states": states})

def confirm(reference):
    """Ask Paystack itself whether the order was paid in full."""
    order = Order.objects.filter(reference=reference).first()
    if order and order.status == "pending":
        try:
            d = requests.get(API + "verify/" + order.reference, headers=auth(), timeout=20).json()["data"]
            if d["status"] == "success" and d["currency"] == "NGN" and d["amount"] >= int(order.total * 100):
                if not Order.objects.filter(pk=order.pk, status="pending").update(status="paid"):
                    order.refresh_from_db()
                    return order
                order.status = "paid"
                reduce_stock(order)
                lines = "\n".join(f"{i['title']} x {i['qty']}" for i in order.items)
                send_mail(f"Order {order.reference} confirmed",
                          f"Thank you, {order.name}.\n\n{lines}\nTotal: NGN {order.total}\nKeep your reference to track your order.",
                          settings.DEFAULT_FROM_EMAIL, [order.email], fail_silently=True)
        except (requests.RequestException, ValueError, KeyError, TypeError):
            pass
    return order

def callback(request):
    order = confirm(request.GET.get("reference", ""))
    if order and order.status != "pending":
        request.session.pop("cart_data_obj", None)
    return redirect(reverse("shop:track") + "?reference=" + order.reference) if order and request.user.is_authenticated and order.user == request.user else render(request, "shop/track.html", {"order": order, "searched": True})

@csrf_exempt
@require_POST
def webhook(request):
    signature = hmac.new(settings.PAYSTACK_SECRET_KEY.encode(), request.body, hashlib.sha512).hexdigest()
    if not hmac.compare_digest(signature.encode(), request.headers.get("x-paystack-signature", "").encode()):
        return HttpResponse(status=401)
    event = json.loads(request.body)
    if event.get("event") == "charge.success":
        confirm(event["data"]["reference"])
    return HttpResponse(status=200)

def track(request):
    ref = (request.POST.get("reference") or request.GET.get("reference") or "").strip()
    email = request.POST.get("email", "").strip()
    order = None
    if ref and request.method == "POST":
        order = Order.objects.filter(reference__iexact=ref, email__iexact=email).first()
    elif ref and request.user.is_authenticated:
        order = Order.objects.filter(reference=ref, user=request.user).first()
    steps = []
    if order and order.status not in ("pending", "cancelled"):
        names = ["paid", "processing", "shipped", "delivered"]
        steps = [(n.title(), i <= names.index(order.status)) for i, n in enumerate(names)]
    eta = rate(order.state)[1] if order else ""
    return render(request, "shop/track.html", {"order": order, "searched": bool(ref), "steps": steps, "eta": eta})

@login_required
def my_orders(request):
    orders = Order.objects.filter(user=request.user).order_by("-created")
    return render(request, "shop/orders.html", {"orders": orders})

def info(request):
    return render(request, "shop/info.html", {"states": [(s, *rate(s)) for s in STATES]})
