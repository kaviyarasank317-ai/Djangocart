from django.http import JsonResponse
from django.shortcuts import redirect, render
from shop.forms import CustomUserForm
from .models import *
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
import json


def home(request):
    products = Product.objects.filter(status=0)
    return render(request, 'shop/index.html', {'products': products})


def search(request):
    query = request.GET.get('q', '').strip()
    products = Product.objects.filter(status=0)
    if query:
        products = products.filter(name__icontains=query)
    else:
        products = products.none()
    return render(request, 'shop/search.html', {'products': products, 'query': query})


def favviewpage(request):
    if request.user.is_authenticated:
        fav = Favourite.objects.filter(user=request.user)
        return render(request, "shop/fav.html", {"fav": fav})
    else:
        return redirect("/login")


def remove_fav(request, fid):
    item = Favourite.objects.get(id=fid)
    item.delete()
    return redirect("/favviewpage")


def cart_page(request):
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user)
        return render(request, "shop/cart.html", {"cart": cart})
    else:
        return redirect("/login")


def remove_cart(request, cid):
    cartitem = Cart.objects.get(id=cid)
    cartitem.delete()
    return redirect("/cart")


def fav_page(request):
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        if request.user.is_authenticated:
            data = json.load(request)
            product_id = data['pid']
            product_status = Product.objects.get(id=product_id)
            if product_status:
                if Favourite.objects.filter(user=request.user.id, product_id=product_id):
                    return JsonResponse({'status': 'Product Already in Favourite'}, status=200)
                else:
                    Favourite.objects.create(user=request.user, product_id=product_id)
                    return JsonResponse({'status': 'Product Added to Favourite'}, status=200)
        else:
            return JsonResponse({'status': 'Login to Add Favourite'}, status=200)
    else:
        return JsonResponse({'status': 'Invalid Access'}, status=200)


def add_to_cart(request):
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        if request.user.is_authenticated:
            data = json.load(request)
            product_qty = data['product_qty']
            product_id = data['pid']
            product_status = Product.objects.get(id=product_id)
            if product_status:
                if Cart.objects.filter(user=request.user.id, product_id=product_id):
                    return JsonResponse({'status': 'Product Already in Cart'}, status=200)
                else:
                    if product_status.quantity >= product_qty:
                        Cart.objects.create(user=request.user, product_id=product_id, product_qty=product_qty)
                        return JsonResponse({'status': 'Product Added to Cart'}, status=200)
                    else:
                        return JsonResponse({'status': 'Product Stock Not Available'}, status=200)
        else:
            return JsonResponse({'status': 'redirect', 'url': '/login'}, status=200)
    else:
        return JsonResponse({'status': 'Invalid Access'}, status=200)


# ── Place Order ──
def place_order(request):
    if not request.user.is_authenticated:
        return redirect("/login")

    cart_items = Cart.objects.filter(user=request.user)
    if not cart_items.exists():
        messages.warning(request, "Your cart is empty!")
        return redirect("/cart")

    if request.method == 'POST':
        address = request.POST.get('address', '').strip()
        phone = request.POST.get('phone', '').strip()

        if not address or not phone:
            messages.error(request, "Please fill in all fields.")
            return redirect("/place_order")

        total = sum(item.total_cost for item in cart_items)

        order = Order.objects.create(
            user=request.user,
            total_amount=total,
            address=address,
            phone=phone,
            status='Pending'
        )

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item.product,
                quantity=item.product_qty,
                price=item.product.selling_price
            )

        cart_items.delete()
        messages.success(request, f"Order #{order.id} placed successfully!")
        return redirect("/my_orders")

    total = sum(item.total_cost for item in cart_items)
    return render(request, 'shop/place_order.html', {'cart': cart_items, 'total': total})


# ── My Orders ──
def my_orders(request):
    if not request.user.is_authenticated:
        return redirect("/login")
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'shop/my_orders.html', {'orders': orders})


# ── Cancel Order ──
def cancel_order(request, oid):
    if not request.user.is_authenticated:
        return redirect("/login")
    try:
        order = Order.objects.get(id=oid, user=request.user)
        if order.status in ['Pending', 'Processing']:
            order.status = 'Cancelled'
            order.save()
            messages.success(request, f"Order #{order.id} has been cancelled.")
        else:
            messages.error(request, f"Order #{order.id} cannot be cancelled as it is already {order.status}.")
    except Order.DoesNotExist:
        messages.error(request, "Order not found.")
    return redirect("/my_orders")


def logout_page(request):
    if request.user.is_authenticated:
        logout(request)
        messages.success(request, "Logged out Successfully")
    return redirect("/")


def login_page(request):
    if request.user.is_authenticated:
        return redirect("/")
    else:
        if request.method == 'POST':
            name = request.POST.get('username')
            pwd = request.POST.get('password')
            user = authenticate(request, username=name, password=pwd)
            if user is not None:
                login(request, user)
                messages.success(request, "Logged in Successfully")
                return redirect("/")
            else:
                messages.error(request, "Invalid User Name or Password")
                return redirect("/login")
        return render(request, "shop/login.html")


def register(request):
    form = CustomUserForm()
    if request.method == 'POST':
        form = CustomUserForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Registration Success You can Login Now..!")
            return redirect('/login')
    return render(request, "shop/register.html", {'form': form})


def collections(request):
    catagory = Catagory.objects.filter(status=0)
    return render(request, "shop/collections.html", {"catagory": catagory})


def collectionsview(request, name):
    if Catagory.objects.filter(name=name, status=0):
        products = Product.objects.filter(category__name=name)
        return render(request, "shop/products/index.html", {"products": products, "category_name": name})
    else:
        messages.warning(request, "No Such Catagory Found")
        return redirect('collections')


def product_details(request, cname, pname):
    if Catagory.objects.filter(name=cname, status=0):
        if Product.objects.filter(name=pname, status=0):
            products = Product.objects.filter(name=pname, status=0).first()
            # check if already in favourites
            is_fav = False
            if request.user.is_authenticated:
                is_fav = Favourite.objects.filter(user=request.user, product=products).exists()
            return render(request, "shop/products/product_details.html", {"products": products, "is_fav": is_fav})
        else:
            messages.error(request, "No Such Product Found")
            return redirect('collections')
    else:
        messages.error(request, "No Such Catagory Found")
        return redirect('collections')