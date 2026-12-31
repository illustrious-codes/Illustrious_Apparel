from core.models import Category, Product

def categories(request):
    return {"categories": Category.objects.all()}


def recently_viewed(request):
    """Remember opened products and offer them to the home page (New Arrivals until then)."""
    seen = request.session.get("recently_viewed", [])
    match = request.resolver_match
    if match and match.url_name == "product-detail":
        pid = match.kwargs.get("pid")
        if pid:
            seen = [pid] + [x for x in seen if x != pid]
            request.session["recently_viewed"] = seen = seen[:6]
        return {}
    if not match or match.url_name != "index":
        return {}
    live = Product.objects.filter(product_status="published")
    found = {p.pid: p for p in live.filter(pid__in=seen)}
    recent = [found[x] for x in seen if x in found]
    return {"recent_products": recent or live.order_by("-id")[:6],
            "recent_title": "Recently Viewed" if recent else "New Arrivals"}
