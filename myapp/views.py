from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.contrib import messages
from .models import Booking
from django.utils.dateparse import parse_date
from django.db.models import Q
from .models import (Product,Category, Cart, CartItem ,Order,OrderItem)


# 1. HOME PAGE
def home(request):
    return render(request, 'home.html')

# 2. MENU PAGE WITH SEARCH AND CATEGORY FILTER

def menu(request):

    # 1. Get available products
    products = Product.objects.filter(
        available=True
    ).select_related('category')

    # 2. Get all categories
    categories = Category.objects.all()

    # 3. Get search query and category
    search_query = request.GET.get('q', '').strip()
    category_name = request.GET.get('category', '').strip()

    # 4. Search products
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )

    # 5. Filter products by category
    if category_name and category_name.lower() != 'all':
        products = products.filter(
            category__name__iexact=category_name
        )

    # 6. Active category
    active_category = (
        category_name.lower()
        if category_name
        else 'all'
    )

    # 7. Return menu page
    return render(request, 'menu.html', {
        'products': products,
        'categories': categories,
        'search_query': search_query,
        'active_category': active_category,
    })

    


# 3. ABOUT PAGE
def about(request):
    return render(request, 'about.html')



# 5. REGISTRATION PAGE
def register(request):

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not username or not email or not password:
            messages.error(request, 'Please fill in all fields.')
            return redirect('register')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match!')
            return redirect('register')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists!')
            return redirect('register')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered!')
            return redirect('register')

        User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
         # Send registration success email
        try:
            send_mail(
                subject='Feane Restaurant - Registration Successful',
                message=f"""
Hello {username},

Thank you for registering with Feane Restaurant!

Your account has been created successfully.

You can now log in and enjoy our services.

Best regards,
Feane Restaurant Team
                """,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False,
            )

            messages.success(
                request,
                'Registration successful! A confirmation email has been sent.'
            )

        except Exception as e:
            print("REGISTRATION EMAIL ERROR:", e)
            messages.warning(
                request,
                'Your account was created, but the confirmation email could not be sent.'
            )

        return redirect('login')

    return render(request, 'register.html')

        

# 6. LOGIN PAGE
def login(request):

    if request.method == 'POST':

        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            auth_login(request, user)
            return redirect('home')

        messages.error(request, 'Invalid username or password.')

    return render(request, 'login.html')


# 7. ADD PRODUCT TO CART

@login_required(login_url='login')
@require_POST
def add_to_cart(request, product_id):


    product = get_object_or_404(
        Product,
        id=product_id,
        available=True
    )

    cart, created = Cart.objects.get_or_create(
        user=request.user
    )

    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': 1}
    )

    if not created:
        cart_item.quantity += 1
        cart_item.save()

    messages.success(request, 'Food added to your cart!')

    return redirect('cart')




# 8. CART PAGE
@login_required(login_url='login')
def cart(request):

    user_cart, created = Cart.objects.get_or_create(
        user=request.user
    )

    cart_items = user_cart.items.select_related('product').all()

    total = user_cart.total()

    return render(request, 'cart.html', {
        'cart_items': cart_items,
        'total': total
    })

# INCREASE PRODUCT QUANTITY
@login_required(login_url='login')
@require_POST
def increase_quantity(request, item_id):

    item = get_object_or_404(
        CartItem,
        id=item_id,
        cart__user=request.user
    )

    item.quantity += 1
    item.save()

    return redirect('cart')


# DECREASE PRODUCT QUANTITY
@login_required(login_url='login')
@require_POST
def decrease_quantity(request, item_id):

    item = get_object_or_404(
        CartItem,
        id=item_id,
        cart__user=request.user
    )

    if item.quantity > 1:
        item.quantity -= 1
        item.save()
    else:
        item.delete()

    return redirect('cart')


# REMOVE PRODUCT FROM CART
@login_required(login_url='login')
@require_POST
def remove_from_cart(request, item_id):

    item = get_object_or_404(
        CartItem,
        id=item_id,
        cart__user=request.user
    )

    item.delete()

    messages.success(request, 'Product removed from cart.')

    return redirect('cart')

def book(request):
    if request.method == 'POST':

        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        persons = request.POST.get('persons', '').strip()
        booking_date = request.POST.get('booking_date', '').strip()

        # Check that all fields are filled
        if not all([name, email, phone, persons, booking_date]):
            messages.error(request, 'Please fill in all booking fields.')
            return redirect('book')

        # Validate number of persons
        try:
            persons = int(persons)
            if persons < 1:
                raise ValueError
        except ValueError:
            messages.error(request, 'Please enter a valid number of persons.')
            return redirect('book')

        # Validate booking date
        booking_date = parse_date(booking_date)

        if booking_date is None:
            messages.error(request, 'Please enter a valid booking date.')
            return redirect('book')

        # Save booking with default status: Pending
        booking = Booking.objects.create(
            user=request.user if request.user.is_authenticated else None,
            name=name,
            email=email,
            phone=phone,
            persons=persons,
            booking_date=booking_date,
            status='Pending'
        )

        # Send the first email to the customer
        try:
            send_mail(
                subject='Feane Restaurant - Booking Request Received',
                message=f"""
Hello {booking.name},

Thank you for booking a table at Feane Restaurant!

We have received your booking request.

Your booking details:
Name: {booking.name}
Email: {booking.email}
Phone: {booking.phone}
Date: {booking.booking_date}
Number of Persons: {booking.persons}

Booking Status: Pending

We will send you another email after the restaurant confirms your booking.

Thank you,
Feane Restaurant
""",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[booking.email],
                fail_silently=False,
            )

            messages.success(
                request,
                'Your booking request was received! A confirmation email has been sent.'
            )

        except Exception as e:
            print("BOOKING EMAIL ERROR:", e)
            messages.warning(
                request,
                'Your booking was saved, but the email could not be sent. Please check your email settings.'
            )

        return redirect('book')

    return render(request, 'book.html')

# CHECKOUT PAGE
@login_required(login_url='login')
def checkout(request):

    cart = get_object_or_404(Cart, user=request.user)

    cart_items = cart.items.select_related('product').all()

    if not cart_items.exists():
        messages.error(request, 'Your cart is empty.')
        return redirect('cart')

    total = cart.total()

    if request.method == 'POST':

        full_name = request.POST.get('full_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        email = request.POST.get('email', '').strip()
        address = request.POST.get('address', '').strip()
        city = request.POST.get('city', '').strip()
        state = request.POST.get('state', '').strip()
        pincode = request.POST.get('pincode', '').strip()
        payment_method = request.POST.get('payment_method', '').strip()

        # Validate required fields
        if not all([
            full_name, phone, email, address,
            city, state, pincode, payment_method
        ]):
            messages.error(request, 'Please fill in all delivery details.')
            return redirect('checkout')

        # Validate email
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, 'Please enter a valid email address.')
            return redirect('checkout')

        # Validate phone and PIN code
        if not phone.isdigit() or not (10 <= len(phone) <= 15):
            messages.error(request, 'Please enter a valid phone number.')
            return redirect('checkout')

        if not pincode.isdigit() or len(pincode) != 6:
            messages.error(request, 'Please enter a valid 6-digit PIN code.')
            return redirect('checkout')

        # Online payment will be integrated with Razorpay next.
        if payment_method == 'ONLINE':
            messages.info(
                request,
                'Online payment is not available yet. Please choose Cash on Delivery.'
            )
            return redirect('checkout')

        if payment_method != 'COD':
            messages.error(request, 'Please select a valid payment method.')
            return redirect('checkout')

        # Save order and order items together
        with transaction.atomic():

            order = Order.objects.create(
                user=request.user,
                full_name=full_name,
                phone=phone,
                email=email,
                address=address,
                city=city,
                state=state,
                pincode=pincode,
                payment_method='COD',
                payment_status='Pending',
                order_status='Pending',
                total_amount=total,
            )

            for item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    product_name=item.product.name,
                    price=item.product.price,
                    quantity=item.quantity,
                )

            # Empty the cart only after the order is saved
            cart.items.all().delete()

        messages.success(
            request,
            'Your order has been placed successfully!'
        )

        return redirect('order_success', order_id=order.id)

    return render(request, 'checkout.html', {
        'cart_items': cart_items,
        'total': total,
    })


# ORDER SUCCESS PAGE
@login_required(login_url='login')
def order_success(request, order_id):

    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    return render(request, 'order_success.html', {
        'order': order,
    })