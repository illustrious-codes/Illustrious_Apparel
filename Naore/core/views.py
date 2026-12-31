from email import message
from math import log
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib import messages
from django.template.loader import render_to_string
from django.shortcuts import render
from django.templatetags.static import static

from core.models import Product, Category, Vendor, CartOrder, CartOrderItems, ProductImages,ProductReview,wishlist, Address 

from django.urls import reverse
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from paypal.standard.forms import PayPalPaymentsForm

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

def index(request):
    # products = Product.objects.all().order_by("-id")
    # products = Product.objects.filter(featured=True).order_by("-id")
    products = Product.objects.filter(product_status="published", featured=True)
    categories = Category.objects.all()


    context = {
        "products":products,
        "categories":categories
    }
    return render(request, 'core/index.html', context)


def product_list_view(request):
    products = Product.objects.filter(product_status="published")


    context = {
        "products":products
    }
    return render(request, 'core/product-list.html', context)


# def category_list_view(request):
#     # categories = Category.objects.filter(product_status="published")
#     categories = Category.objects.all()


#     context = {
#         "categories":categories
#     }
#     return render(request, 'core/category-list.html', context)

def category_product_list_view(request, cid):
    category = Category.objects.get(cid=cid)
    products = Product.objects.filter(product_status="published", category=category)
    categories = Category.objects.all()
    

    
    context = {
        "category":category,
        "products":products,
        "categories":categories,

    }
    return render(request, "core/category-product-list.html", context)


def product_detail_view(request, pid):
    product = Product.objects.get(pid=pid)
    p_image = product.p_images.all()

    try:
        if product.image:
            og_image_url = product.image.url
        else:
            og_image_url = request.build_absolute_uri(static('images/meta.jpg'))
    except Exception:
        og_image_url = request.build_absolute_uri(static('images/meta.jpg'))

    context = {
        "p": product,
        "p_image": p_image,
        "og_image_url": og_image_url,
    }
    return render(request, 'core/product-detail.html', context)


# def search_view(request):
#     query = request.GET.get("q")

#     products = Product.objects.filter(title__icontains=query).order_by("-date")
#     context = {
#         "products": products,
#         "query": query,
#     }
#     return render(request, "core/search.html", context)


def search_view(request):
    query = request.GET.get("q", "").strip()  # Always returns a clean string

    products = Product.objects.filter(title__icontains=query).order_by("-date")
    categories = Category.objects.all()
    
    context = {
        "products": products,
        "query": query,
        "categories": categories,

    }
    return render(request, "core/search.html", context)


def add_to_cart(request):
    # Price, title and image come from the database, never from the browser.
    product = get_object_or_404(Product, pid=request.GET.get("pid"))
    try:
        qty = max(1, int(request.GET.get("qty", 1)))
    except ValueError:
        qty = 1
    options = getattr(product, "options", None)
    sizes = options.size_list() if options else []
    colours = [name for name, _ in options.colour_list()] if options else []
    size, colour = request.GET.get("size", ""), request.GET.get("colour", "")
    if (sizes and size not in sizes) or (colours and colour not in colours):
        return JsonResponse({"error": "Choose a size and colour"}, status=400)
    size, colour = size if sizes else "", colour if colours else ""
    variant = ", ".join(x for x in (size, colour) if x)
    key = f"{product.id}-{size}-{colour}"
    cart_data = request.session.get("cart_data_obj", {})
    if key in cart_data:
        cart_data[key]["qty"] = int(cart_data[key]["qty"]) + qty
    else:
        cart_data[key] = {
            "pid": str(product.pid),
            "title": f"{product.title} ({variant})" if variant else product.title,
            "qty": qty,
            "price": str(product.price),
            "old_price": str(product.old_price),
            "image": product.image.url if product.image else "",
        }
    request.session["cart_data_obj"] = cart_data
    return JsonResponse({"data": cart_data, "totalcartitems": len(cart_data)})

def cart_view(request):
    cart_total_amount = 0
    
    if 'cart_data_obj' in request.session:

        cart_data = request.session['cart_data_obj']

        for p_id, item in cart_data.items():
            price = float(item["price"].replace("#", "").strip())
            qty = int(item['qty'])
            
            item_total = price * qty    # <-- calculate per item subtotal
            item["item_total"] = round(item_total, 2)  # <-- store it

            cart_total_amount += item_total

        # save updated cart data back to session
        request.session['cart_data_obj'] = cart_data

        return render(request, "core/cart.html", {
            "cart_data": cart_data,
            "totalcartitems": len(cart_data),
            "cart_total_amount": round(cart_total_amount, 2)
        })

    else:
        messages.warning(request, "Your cart is empty")
        return redirect("core:index")


# def delete_item_from_cart(request):
#     product_id = str(request.GET('id'))
#     if 'cart_data_obj' in request.session:
#         if product_id in request.session["cart_data_obj"]:
#             cart_data = request.session["cart_data_obj"]
#             del request.session["cart_data_obj"][product_id]
#             request.session["cart_data_obj"] = cart_data



#     cart_total_amount = 0
    
#     if 'cart_data_obj' in request.session:

#         cart_data = request.session['cart_data_obj']

#         for p_id, item in cart_data.items():
#             price = float(item["price"].replace("#", "").strip())
#             qty = int(item['qty'])
            
#             item_total = price * qty    # <-- calculate per item subtotal
#             item["item_total"] = round(item_total, 2)  # <-- store it

#             cart_total_amount += item_total

#     context = render_to_string("core/async/cart-list.html", "cart_data": request.session["cart_data"], "totalcartitems": len(request.session["cart_data_obj"]), "cart_total_amount": round(cart_total_amount, 2))
#     return JsonResponse({"data": context, "totalcartitems": len(request.session["cart_data_obj"]) })
    





# def delete_item_from_cart(request):
#     product_id = request.GET.get("id")   # Corrected

#     # Delete item from session cart
#     if 'cart_data_obj' in request.session:
#         cart_data = request.session["cart_data_obj"]
#         if product_id in cart_data:
#             del cart_data[product_id]
#             request.session["cart_data_obj"] = cart_data

#     # Recalculate totals
#     cart_total_amount = 0
#     cart_data = request.session.get("cart_data_obj", {})

#     for p_id, item in cart_data.items():
#         price = float(item["price"].replace("#", "").strip())
#         qty = int(item["qty"])
#         item_total = price * qty
#         item["item_total"] = round(item_total, 2)
#         cart_total_amount += item_total

#     # Render updated cart list
#     context_html = render_to_string(
#         "core/async/cart-list.html",
#         {
#             "cart_data": cart_data,
#             "totalcartitems": len(cart_data),
#             "cart_total_amount": round(cart_total_amount, 2),
#         },
#         request=request
#     )

#     return JsonResponse({
#         "data": context_html,
#         "totalcartitems": len(cart_data)
#     })



def delete_item_from_cart(request):
    product_id = request.GET.get("id")   # Get ID safely

    # Delete item from cart session
    if "cart_data_obj" in request.session:
        cart_data = request.session["cart_data_obj"]

        if product_id in cart_data:
            del cart_data[product_id]
            request.session["cart_data_obj"] = cart_data  # Save updated

    # Recalculate totals
    cart_total_amount = 0
    cart_data = request.session.get("cart_data_obj", {})

    for p_id, item in cart_data.items():
        price = float(item["price"].replace("#", "").strip())
        qty = int(item["qty"])

        item_total = price * qty
        item["item_total"] = round(item_total, 2)  # Add updated total

        cart_total_amount += item_total

    # Render updated cart list
    context_html = render_to_string(
        "core/async/cart-list.html",
        {
            "cart_data": cart_data,
            "totalcartitems": len(cart_data),
            "cart_total_amount": round(cart_total_amount, 2),
        },
        request=request
    )

    return JsonResponse({
        "data": context_html,
        "totalcartitems": len(cart_data)
    })



# def update_cart(request):
#     product_id = request.GET.get("id")
#     product_qty = request.GET.get("qty")  

    
#     # Update item in cart
#     if "cart_data_obj" in request.session:
#         cart_data = request.session["cart_data_obj"]

#         if product_id in cart_data:
#             cart_data[product_id]['qty'] = product_qty   # FIXED
#             request.session["cart_data_obj"] = cart_data

#     # Recalculate totals
#     cart_total_amount = 0
#     cart_data = request.session.get("cart_data_obj", {})

#     for p_id, item in cart_data.items():
#         price = float(item["price"].replace("#", "").strip())
#         qty = int(item['qty'])

#         item_total = price * qty
#         item["item_total"] = round(item_total, 2)
#         cart_total_amount += item_total

#     # Render updated cart
#     context_html = render_to_string(
#         "core/async/cart-list.html",
#         {
#             "cart_data": cart_data,
#             "totalcartitems": len(cart_data),
#             "cart_total_amount": round(cart_total_amount, 2),
#         },
#         request=request
#     )

#     return JsonResponse({
#         "data": context_html,
#         "totalcartitems": len(cart_data)
#     })




def update_cart(request):
    product_id = request.GET.get("id")
    product_qty = request.GET.get("qty")

    # Force valid qty
    if not product_qty or not str(product_qty).isdigit():
        product_qty = "1"

    # Update item in cart
    if "cart_data_obj" in request.session:
        cart_data = request.session["cart_data_obj"]

        if product_id in cart_data:
            cart_data[product_id]["qty"] = product_qty
            request.session["cart_data_obj"] = cart_data

    # Recalculate totals
    cart_total_amount = 0
    cart_data = request.session.get("cart_data_obj", {})

    for p_id, item in cart_data.items():
        price = float(item["price"].replace("#", "").replace(",", "").strip())

        # prevent NoneType
        qty_raw = item.get("qty")
        if not qty_raw or not str(qty_raw).isdigit():
            qty = 1
            item["qty"] = "1"  # fix it in the session
        else:
            qty = int(qty_raw)

        item_total = price * qty
        item["item_total"] = round(item_total, 2)
        cart_total_amount += item_total

    request.session.modified = True

    # Render updated cart
    context_html = render_to_string(
        "core/async/cart-list.html",
        {
            "cart_data": cart_data,
            "totalcartitems": len(cart_data),
            "cart_total_amount": round(cart_total_amount, 2),
        },
        request=request
    )

    return JsonResponse({
        "data": context_html,
        "totalcartitems": len(cart_data)
    })




@login_required
def checkout_view(request):
    host = request.get_host()
    paypal_dict = {
        "business": settings.PAYPAL_RECEIVER_EMAIL,
        "amount": "100.00",
        "item_name": "Order-Item-No-3",
        "invoice": "INVOICE_NO-3",
        "currency_code": "USD",
        "notify_url": 'http://{}{}'.format(host, reverse("core:paypal-ipn")),
        "return_url": 'http://{}{}'.format(host, reverse("core:paypal-completed")),
        "cancel_return": 'http://{}{}'.format(host, reverse("core:paypal-failed")),

    }

    paypal_payment_button = PayPalPaymentsForm(initial=paypal_dict)
  
    cart_total_amount = 0 
    if "cart_data_obj" in request.session:
        for p_id, item in request.session["cart_data_obj"].items():
            # cart_total_amount += int(item['qty']) * float(item["price"])
            
            price_str = item["price"].replace('#', '').replace('₦', '').replace('$', '')
            price = float(price_str)
            cart_total_amount += int(item['qty']) * price


        return render(request, "core/checkout.html", {
            "cart_data": request.session["cart_data_obj"],
            "totalcartitems": len(request.session["cart_data_obj"]),
            "cart_total_amount": round(cart_total_amount, 2),
            'paypal_payment_button':paypal_payment_button
        })


def payment_completed_view(request):
    return render(request, 'core/payment-completed.html')

def payment_failed_view(request):
    return render(request, 'core/payment-failed.html')



def category_product_list(request, cid):
    category = get_object_or_404(Category, cid=cid)
    products = Product.objects.filter(category=category)
    categories = Category.objects.all()  # ← needed for nav + footer

    context = {
        'category': category,
        'products': products,
        'categories': categories,  # ← without this, the page breaks
    }
    return render(request, 'core/category-product-list.html', context)


def robots_txt(request):
    return render(request, "robots.txt", content_type="text/plain")