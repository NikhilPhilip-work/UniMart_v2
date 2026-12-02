import os
import uuid
from datetime import date
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.paginator import Paginator
from django.conf import settings
from django.db import models
from django.db.models import Avg, Count, Q
from django.http import JsonResponse
from .models import StudentProfile, Category, Item, ItemImage, TransactionRequest, Review
from .forms import RegisterForm, LoginForm, ListItemForm


def home(request):
    """Homepage view with live recent listings from the database."""
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('marketplace:staff_admin_dashboard')

    recent_items = Item.objects.filter(is_available=1).select_related('category', 'seller').order_by('-created_at')[:6]
    return render(request, 'marketplace/index.html', {'recent_items': recent_items})


def about(request):
    """About Us page."""
    return render(request, 'marketplace/about.html')


def search_suggestions_api(request):
    """
    Asynchronous Fetch API endpoint for live instant search suggestions.
    Demonstrates AJAX/Fetch API with JSON responses.
    """
    query = request.GET.get('q', '').strip()
    listing_type = request.GET.get('type', '').strip()

    if len(query) < 2:
        return JsonResponse({'results': []})

    items = Item.objects.filter(is_available=1, title__icontains=query).select_related('category')
    if listing_type in ['buy', 'rent', 'exchange']:
        items = items.filter(listing_type=listing_type)

    results = []
    for item in items[:6]:
        price_display = f"₹{item.price:.0f}"
        if item.listing_type == 'rent':
            price_display = f"₹{item.price:.0f} ({item.rent_duration or 'per day'})"
        elif item.listing_type == 'exchange':
            price_display = f"Swap: {item.exchange_for or 'Open'}"

        results.append({
            'id': item.id,
            'title': item.title,
            'category': item.category.name if item.category else '',
            'listing_type': item.listing_type.capitalize(),
            'price': price_display,
            'condition': item.condition,
            'image': item.image or '',
            'url': f"/item/{item.id}/",
        })

    return JsonResponse({'results': results})


def register_view(request):
    """Student Registration View."""
    if request.user.is_authenticated:
        return redirect('marketplace:home')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            reg_number = form.cleaned_data['registration_number']
            email = form.cleaned_data['university_email']
            password = form.cleaned_data['password']

            # Step 1: Create Django user in auth_user
            user = User.objects.create_user(
                username=reg_number,
                email=email,
                password=password,
                first_name=form.cleaned_data['full_name']
            )

            # Step 2: Create StudentProfile in student_profile table
            StudentProfile.objects.create(
                user_id=user.id,
                full_name=form.cleaned_data['full_name'],
                university_email=email,
                registration_number=reg_number,
                phone_number=form.cleaned_data['phone_number'],
                department=form.cleaned_data['department'],
                course=form.cleaned_data['course']
            )

            messages.success(request, 'Registration successful! You can now log in.')
            return redirect('marketplace:login')
    else:
        form = RegisterForm()

    return render(request, 'marketplace/register.html', {'form': form})


def login_view(request):
    """Student Login View."""
    if request.user.is_authenticated:
        return redirect('marketplace:home')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            reg_number = form.cleaned_data['registration_number']
            password = form.cleaned_data['password']

            user = authenticate(request, username=reg_number, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {user.first_name or user.username}!')

                # If staff/admin logs in, direct directly to the Admin Portal
                if user.is_staff:
                    return redirect('marketplace:staff_admin_dashboard')

                next_url = request.GET.get('next') or 'marketplace:home'
                return redirect(next_url)
            else:
                messages.error(request, 'Invalid 7-digit Registration Number or Password.')
    else:
        form = LoginForm()

    return render(request, 'marketplace/login.html', {'form': form})


def logout_view(request):
    """Student Logout View."""
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('marketplace:home')


# =========================================================================
# LIST AN ITEM VIEW (Protected - Logged-in students only)
# =========================================================================
@login_required(login_url='marketplace:login')
def list_item_view(request):
    """
    Allows a logged-in student to create a Buy, Rent, or Exchange listing.
    Supports ?type=buy, ?type=rent, or ?type=exchange to pre-select and customize flow.
    The seller_id is strictly populated from request.user.
    Supports up to 5 uploaded images saved in media/items/.
    """
    if request.user.is_staff:
        messages.info(request, "Staff administrators cannot post campus student listings.")
        return redirect('marketplace:staff_admin_dashboard')

    preset_type = request.GET.get('type', '').strip().lower()
    if preset_type not in ['buy', 'rent', 'exchange']:
        preset_type = None

    if request.method == 'POST':
        form = ListItemForm(request.POST)
        images = request.FILES.getlist('images')

        # Validate image count (max 5)
        if len(images) > 5:
            form.add_error(None, 'You can upload a maximum of 5 images.')

        if form.is_valid():
            listing_type = form.cleaned_data['listing_type']
            price = 0.00
            rent_duration = None
            exchange_for = None

            if listing_type == 'buy':
                price = form.cleaned_data['price']
            elif listing_type == 'rent':
                price = form.cleaned_data['rent_rate']
                rent_duration = form.cleaned_data['rent_duration']
            elif listing_type == 'exchange':
                exchange_for = form.cleaned_data['exchange_for']

            # Step 1: Create Item in `item` table
            item = Item.objects.create(
                seller=request.user,  # Derived strictly from logged-in user
                category=form.cleaned_data['category'],
                title=form.cleaned_data['title'],
                description=form.cleaned_data.get('description', ''),
                listing_type=listing_type,
                condition=form.cleaned_data['condition'],
                price=price,
                rent_duration=rent_duration,
                exchange_for=exchange_for,
                is_available=1
            )

            # Step 2: Handle up to 5 uploaded images
            upload_dir = os.path.join(settings.MEDIA_ROOT, 'items')
            os.makedirs(upload_dir, exist_ok=True)

            first_image_url = None

            for idx, img_file in enumerate(images[:5]):
                ext = os.path.splitext(img_file.name)[1].lower()
                if ext not in ['.jpg', '.jpeg', '.png', '.webp']:
                    continue

                unique_filename = f"{uuid.uuid4().hex[:10]}_{img_file.name}"
                saved_path = os.path.join(upload_dir, unique_filename)

                with open(saved_path, 'wb+') as destination:
                    for chunk in img_file.chunks():
                        destination.write(chunk)

                relative_url = f"{settings.MEDIA_URL}items/{unique_filename}"

                ItemImage.objects.create(
                    item=item,
                    image_path=relative_url
                )

                if idx == 0:
                    first_image_url = relative_url

            if first_image_url:
                item.image = first_image_url
                item.save()

            messages.success(request, f'Listing "{item.title}" published successfully!')

            if listing_type == 'exchange':
                return redirect('marketplace:exchange')
            elif listing_type == 'rent':
                return redirect('marketplace:rent')
            else:
                return redirect('marketplace:buy')
    else:
        initial_data = {'listing_type': preset_type} if preset_type else {}
        form = ListItemForm(initial=initial_data)

    return render(request, 'marketplace/list_item.html', {'form': form, 'preset_type': preset_type})


# =========================================================================
# 1. DEDICATED BUY HUB VIEW (Buy / For Sale only)
# =========================================================================
def buy_hub_view(request):
    """
    Displays all available Buy (For Sale) listings exclusively with server-side
    search, category, condition, price range filters, sorting, and pagination.
    """
    items = Item.objects.filter(is_available=1, listing_type='buy').select_related('category', 'seller')

    query = request.GET.get('q', '').strip()
    if query:
        items = items.filter(title__icontains=query)

    category_id = request.GET.get('category', '').strip()
    if category_id:
        items = items.filter(category_id=category_id)

    condition = request.GET.get('condition', '').strip()
    if condition:
        items = items.filter(condition=condition)

    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()
    if min_price:
        try:
            items = items.filter(price__gte=float(min_price))
        except ValueError:
            pass
    if max_price:
        try:
            items = items.filter(price__lte=float(max_price))
        except ValueError:
            pass

    sort_by = request.GET.get('sort', 'newest').strip()
    if sort_by == 'price_low':
        items = items.order_by('price')
    elif sort_by == 'price_high':
        items = items.order_by('-price')
    else:
        items = items.order_by('-created_at')

    paginator = Paginator(items, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all().order_by('name')

    context = {
        'page_obj': page_obj,
        'categories': categories,
        'selected_q': query,
        'selected_category': category_id,
        'selected_condition': condition,
        'selected_min_price': min_price,
        'selected_max_price': max_price,
        'selected_sort': sort_by,
        'total_count': items.count(),
    }
    return render(request, 'marketplace/buy_hub.html', context)


# =========================================================================
# 2. DEDICATED RENT HUB VIEW (Rent only)
# =========================================================================
def rent_hub_view(request):
    """
    Displays all available Rent listings exclusively with server-side
    search, category, duration filter, rate filters, sorting, and pagination.
    """
    items = Item.objects.filter(is_available=1, listing_type='rent').select_related('category', 'seller')

    query = request.GET.get('q', '').strip()
    if query:
        items = items.filter(title__icontains=query)

    category_id = request.GET.get('category', '').strip()
    if category_id:
        items = items.filter(category_id=category_id)

    duration = request.GET.get('duration', '').strip()
    if duration:
        items = items.filter(rent_duration__icontains=duration)

    condition = request.GET.get('condition', '').strip()
    if condition:
        items = items.filter(condition=condition)

    min_rate = request.GET.get('min_rate', '').strip()
    max_rate = request.GET.get('max_rate', '').strip()
    if min_rate:
        try:
            items = items.filter(price__gte=float(min_rate))
        except ValueError:
            pass
    if max_rate:
        try:
            items = items.filter(price__lte=float(max_rate))
        except ValueError:
            pass

    sort_by = request.GET.get('sort', 'newest').strip()
    if sort_by == 'rate_low':
        items = items.order_by('price')
    elif sort_by == 'rate_high':
        items = items.order_by('-price')
    else:
        items = items.order_by('-created_at')

    paginator = Paginator(items, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all().order_by('name')

    context = {
        'page_obj': page_obj,
        'categories': categories,
        'selected_q': query,
        'selected_category': category_id,
        'selected_duration': duration,
        'selected_condition': condition,
        'selected_min_rate': min_rate,
        'selected_max_rate': max_rate,
        'selected_sort': sort_by,
        'total_count': items.count(),
    }
    return render(request, 'marketplace/rent_hub.html', context)


# =========================================================================
# DEDICATED EXCHANGE HUB VIEW (Exchange only)
# =========================================================================
def exchange_hub_view(request):
    """
    Displays all available Exchange listings exclusively with server-side
    search, category, desired exchange item filter, sorting, and pagination.
    """
    items = Item.objects.filter(is_available=1, listing_type='exchange').select_related('category', 'seller')

    query = request.GET.get('q', '').strip()
    if query:
        items = items.filter(title__icontains=query)

    category_id = request.GET.get('category', '').strip()
    if category_id:
        items = items.filter(category_id=category_id)

    exchange_for = request.GET.get('exchange_for', '').strip()
    if exchange_for:
        items = items.filter(exchange_for__icontains=exchange_for)

    condition = request.GET.get('condition', '').strip()
    if condition:
        items = items.filter(condition=condition)

    sort_by = request.GET.get('sort', 'newest').strip()
    if sort_by == 'oldest':
        items = items.order_by('created_at')
    else:
        items = items.order_by('-created_at')

    paginator = Paginator(items, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.all().order_by('name')

    context = {
        'page_obj': page_obj,
        'categories': categories,
        'selected_q': query,
        'selected_category': category_id,
        'selected_exchange_for': exchange_for,
        'selected_condition': condition,
        'selected_sort': sort_by,
        'total_count': items.count(),
    }
    return render(request, 'marketplace/exchange_hub.html', context)


# =========================================================================
# PRODUCT DETAILS VIEW
# =========================================================================
def item_detail_view(request, pk):
    """
    Displays full product details. Includes image gallery (item_image),
    seller profile, related listings, and user's pending request status.
    Active students see available items; the item's seller, buyers involved
    in transactions, or staff admins can view off-market/sold items with an
    off-market warning notice.
    """
    is_involved = False
    if request.user.is_authenticated:
        if request.user.is_staff or Item.objects.filter(pk=pk, seller=request.user).exists():
            is_involved = True
        elif TransactionRequest.objects.filter(item_id=pk, buyer=request.user).exists():
            is_involved = True

    if is_involved:
        item = get_object_or_404(Item.objects.select_related('category', 'seller'), pk=pk)
    else:
        item = get_object_or_404(Item.objects.select_related('category', 'seller'), pk=pk, is_available=1)

    images = item.images.all()
    seller_profile = StudentProfile.objects.filter(user=item.seller).first()

    # Check if logged-in user already has an active/pending/accepted request on this item
    existing_request = None
    user_exchange_items = []
    if request.user.is_authenticated and request.user != item.seller:
        existing_request = TransactionRequest.objects.filter(
            item=item,
            buyer=request.user,
            status__in=['pending', 'accepted']
        ).first()

        # If it's an exchange item, fetch buyer's own active listings they can offer
        if item.listing_type == 'exchange':
            user_exchange_items = Item.objects.filter(seller=request.user, is_available=1)

    # Related items in the same category (excluding current item)
    related_items = Item.objects.filter(
        category=item.category,
        is_available=1
    ).exclude(pk=item.pk).select_related('category', 'seller')[:3]

    # For rental items, check any already accepted/booked date ranges to display
    booked_rentals = []
    if item.listing_type == 'rent':
        booked_rentals = TransactionRequest.objects.filter(
            item=item,
            request_type='rent',
            status='accepted',
            rental_end_date__gte=date.today()
        ).order_by('rental_start_date')

    context = {
        'item': item,
        'images': images,
        'seller_profile': seller_profile,
        'related_items': related_items,
        'existing_request': existing_request,
        'user_exchange_items': user_exchange_items,
        'booked_rentals': booked_rentals,
        'today_str': date.today().isoformat(),
    }
    return render(request, 'marketplace/item_detail.html', context)


# =========================================================================
# MY LISTINGS VIEW
# =========================================================================
@login_required
def my_listings_view(request):
    """
    Displays all listings created by the currently logged-in student,
    including active and inactive/sold listings, with actions to edit,
    toggle status, and delete.
    """
    listings = Item.objects.filter(seller=request.user).select_related('category').order_by('-created_at')

    # Quick counters
    total_listings = listings.count()
    active_count = listings.filter(is_available=1).count()
    inactive_count = total_listings - active_count

    context = {
        'listings': listings,
        'total_listings': total_listings,
        'active_count': active_count,
        'inactive_count': inactive_count,
    }
    return render(request, 'marketplace/my_listings.html', context)


# =========================================================================
# EDIT LISTING VIEW
# =========================================================================
@login_required
def edit_item_view(request, pk):
    """
    Allows a student to edit only their own listing.
    Ensures backend ownership verification (request.user == item.seller).
    Supports updating details and uploading additional images up to 5 total.
    """
    item = get_object_or_404(Item, pk=pk)

    # Security check: Student cannot edit another student's listing
    if item.seller != request.user:
        messages.error(request, "Permission denied: You can only edit your own listings.")
        return redirect('marketplace:my_listings')

    existing_images = item.images.all()

    if request.method == 'POST':
        form = ListItemForm(request.POST)
        if form.is_valid():
            # Validate max image constraint
            new_files = request.FILES.getlist('images')
            total_images_count = existing_images.count() + len(new_files)
            if total_images_count > 5:
                form.add_error(None, f"This item already has {existing_images.count()} photo(s). Adding {len(new_files)} would exceed the 5-photo limit.")
                return render(request, 'marketplace/edit_item.html', {'form': form, 'item': item, 'existing_images': existing_images})

            listing_type = form.cleaned_data['listing_type']
            price = 0.00
            rent_duration = None
            exchange_for = None

            if listing_type == 'buy':
                price = form.cleaned_data['price']
            elif listing_type == 'rent':
                price = form.cleaned_data['rent_rate']
                rent_duration = form.cleaned_data['rent_duration']
            elif listing_type == 'exchange':
                exchange_for = form.cleaned_data['exchange_for']

            # Update item attributes
            item.category = form.cleaned_data['category']
            item.title = form.cleaned_data['title']
            item.description = form.cleaned_data.get('description', '')
            item.listing_type = listing_type
            item.condition = form.cleaned_data['condition']
            item.price = price
            item.rent_duration = rent_duration
            item.exchange_for = exchange_for

            # Save uploaded new images if any
            if new_files:
                upload_dir = os.path.join(settings.MEDIA_ROOT, 'items')
                os.makedirs(upload_dir, exist_ok=True)

                for img_file in new_files:
                    ext = os.path.splitext(img_file.name)[1].lower()
                    if ext not in ['.jpg', '.jpeg', '.png', '.webp']:
                        continue

                    unique_filename = f"{uuid.uuid4().hex[:10]}_{img_file.name}"
                    saved_path = os.path.join(upload_dir, unique_filename)

                    with open(saved_path, 'wb+') as destination:
                        for chunk in img_file.chunks():
                            destination.write(chunk)

                    relative_url = f"{settings.MEDIA_URL}items/{unique_filename}"
                    ItemImage.objects.create(item=item, image_path=relative_url)

                    # If item had no cover image, set this as primary cover
                    if not item.image:
                        item.image = relative_url

            item.save()
            messages.success(request, f'Listing "{item.title}" updated successfully!')
            return redirect('marketplace:item_detail', pk=item.pk)
    else:
        # Pre-fill initial form values
        initial_data = {
            'listing_type': item.listing_type,
            'title': item.title,
            'description': item.description,
            'category': item.category,
            'condition': item.condition,
            'price': item.price if item.listing_type == 'buy' else None,
            'rent_rate': item.price if item.listing_type == 'rent' else None,
            'rent_duration': item.rent_duration,
            'exchange_for': item.exchange_for,
        }
        form = ListItemForm(initial=initial_data)

    return render(request, 'marketplace/edit_item.html', {
        'form': form,
        'item': item,
        'existing_images': existing_images
    })


# =========================================================================
# TOGGLE LISTING AVAILABILITY (ACTIVE / SOLD / INACTIVE)
# =========================================================================
@login_required
def toggle_item_status_view(request, pk):
    """
    Toggles is_available between 1 and 0 (Mark as Sold/Inactive or Reactivate).
    """
    item = get_object_or_404(Item, pk=pk)

    if item.seller != request.user:
        messages.error(request, "Permission denied.")
        return redirect('marketplace:my_listings')

    if item.is_available == 1:
        item.is_available = 0
        messages.info(request, f'"{item.title}" marked as Sold / Inactive.')
    else:
        item.is_available = 1
        messages.success(request, f'"{item.title}" reactivated and visible in catalog!')

    item.save()
    return redirect('marketplace:my_listings')


# =========================================================================
# DELETE LISTING
# =========================================================================
@login_required
def delete_item_view(request, pk):
    """
    Safely deletes a listing created by the current student.
    """
    item = get_object_or_404(Item, pk=pk)

    if item.seller != request.user:
        messages.error(request, "Permission denied.")
        return redirect('marketplace:my_listings')

    if request.method == 'POST':
        item_title = item.title
        # Delete related image records and item
        item.images.all().delete()
        item.delete()
        messages.success(request, f'Listing "{item_title}" was deleted.')
        return redirect('marketplace:my_listings')

    return render(request, 'marketplace/delete_confirm.html', {'item': item})


# =========================================================================
# CREATE TRANSACTION REQUEST (BUY / RENT / EXCHANGE)
# =========================================================================
@login_required
def create_request_view(request, pk):
    """
    Handles submitting a Buy, Rent, or Exchange request from a student.
    Enforces safeguards: no self-requests, no duplicate active requests.
    """
    item = get_object_or_404(Item, pk=pk, is_available=1)

    # Safeguard 1: No self-requests
    if item.seller == request.user:
        messages.error(request, "You cannot send a request for your own listing.")
        return redirect('marketplace:item_detail', pk=item.pk)

    # Safeguard 1b: Staff admin cannot make student purchase/rent/exchange requests
    if request.user.is_staff:
        messages.warning(request, "Administrators cannot send purchase, rental, or exchange requests.")
        return redirect('marketplace:item_detail', pk=item.pk)

    # Safeguard 2: Prevent duplicate pending/accepted requests
    existing = TransactionRequest.objects.filter(
        item=item,
        buyer=request.user,
        status__in=['pending', 'accepted']
    ).first()
    if existing:
        messages.warning(request, f"You already have a {existing.status} request on this item.")
        return redirect('marketplace:my_requests')

    if request.method == 'POST':
        message = request.POST.get('message', '').strip()
        proposed_price = None
        rental_start_date = None
        rental_end_date = None
        offered_item = None

        if item.listing_type == 'buy':
            price_val = request.POST.get('proposed_price', '').strip()
            proposed_price = float(price_val) if price_val else item.price

        elif item.listing_type == 'rent':
            rate_val = request.POST.get('proposed_price', '').strip()
            proposed_price = float(rate_val) if rate_val else item.price
            start_str = request.POST.get('rental_start_date', '').strip()
            end_str = request.POST.get('rental_end_date', '').strip()

            if not start_str or not end_str:
                messages.error(request, "Please provide both rental start date and return date.")
                return redirect('marketplace:item_detail', pk=item.pk)

            try:
                rental_start_date = date.fromisoformat(start_str)
                rental_end_date = date.fromisoformat(end_str)
            except ValueError:
                messages.error(request, "Invalid date format submitted.")
                return redirect('marketplace:item_detail', pk=item.pk)

            # Validation 1: No past dates
            if rental_start_date < date.today():
                messages.error(request, "Rental start date cannot be in the past.")
                return redirect('marketplace:item_detail', pk=item.pk)

            # Validation 2: Return date must be strictly after start date
            if rental_end_date <= rental_start_date:
                messages.error(request, "Return date must be after the rental start date.")
                return redirect('marketplace:item_detail', pk=item.pk)

            # Validation 3: Check overlapping bookings (Anti-double-booking)
            overlapping = TransactionRequest.objects.filter(
                item=item,
                request_type='rent',
                status='accepted',
                rental_start_date__lte=rental_end_date,
                rental_end_date__gte=rental_start_date
            ).first()

            if overlapping:
                messages.error(
                    request,
                    f"Conflict: This item is already booked from {overlapping.rental_start_date.strftime('%b %d')} to {overlapping.rental_end_date.strftime('%b %d, %Y')}. Please choose other dates."
                )
                return redirect('marketplace:item_detail', pk=item.pk)

        elif item.listing_type == 'exchange':
            offered_item_id = request.POST.get('offered_item_id')
            if not offered_item_id:
                messages.error(request, "Please choose an item from your listings to offer for exchange.")
                return redirect('marketplace:item_detail', pk=item.pk)

            offered_item = get_object_or_404(Item, pk=offered_item_id, seller=request.user, is_available=1)

        TransactionRequest.objects.create(
            item=item,
            buyer=request.user,
            seller=item.seller,
            request_type=item.listing_type,
            status='pending',
            proposed_price=proposed_price,
            rental_start_date=rental_start_date,
            rental_end_date=rental_end_date,
            offered_item=offered_item,
            message=message
        )

        messages.success(request, f"Your request for '{item.title}' was sent to the seller!")
        return redirect('marketplace:my_requests')

    return redirect('marketplace:item_detail', pk=item.pk)


# =========================================================================
# MY REQUESTS (SENT REQUESTS)
# =========================================================================
@login_required
def my_requests_view(request):
    """
    Displays all requests sent by the logged-in student to other sellers.
    Reveals seller contact details only if request is accepted.
    """
    requests = TransactionRequest.objects.filter(
        buyer=request.user
    ).select_related('item', 'seller', 'offered_item').order_by('-created_at')

    seller_profiles = {}
    accepted_seller_ids = [r.seller_id for r in requests if r.status in ['accepted', 'completed']]
    if accepted_seller_ids:
        profiles = StudentProfile.objects.filter(user_id__in=accepted_seller_ids)
        for p in profiles:
            seller_profiles[p.user_id] = p

    context = {
        'requests': requests,
        'seller_profiles': seller_profiles,
        'tab': 'sent',
    }
    return render(request, 'marketplace/requests_sent.html', context)


# =========================================================================
# INCOMING REQUESTS (RECEIVED REQUESTS)
# =========================================================================
@login_required
def incoming_requests_view(request):
    """
    Displays all requests received by the logged-in student for their items.
    Allows seller to Accept or Reject with an optional note.
    """
    requests = TransactionRequest.objects.filter(
        seller=request.user
    ).select_related('item', 'buyer', 'offered_item').order_by('-created_at')

    buyer_profiles = {}
    buyer_ids = [r.buyer_id for r in requests]
    if buyer_ids:
        profiles = StudentProfile.objects.filter(user_id__in=buyer_ids)
        for p in profiles:
            buyer_profiles[p.user_id] = p

    context = {
        'requests': requests,
        'buyer_profiles': buyer_profiles,
        'tab': 'incoming',
    }
    return render(request, 'marketplace/requests_incoming.html', context)


# =========================================================================
# RESPOND TO REQUEST (ACCEPT / REJECT)
# =========================================================================
@login_required
def respond_request_view(request, pk):
    """
    Enables seller to accept or reject an incoming request.
    Strict ownership check: request.user == req.seller.
    """
    req_obj = get_object_or_404(TransactionRequest, pk=pk)

    if req_obj.seller != request.user:
        messages.error(request, "Permission denied.")
        return redirect('marketplace:incoming_requests')

    if request.method == 'POST':
        action = request.POST.get('action')
        response_note = request.POST.get('seller_response_note', '').strip()

        if action == 'accept':
            req_obj.status = 'accepted'
            req_obj.seller_response_note = response_note
            req_obj.save()
            messages.success(request, f"You accepted the request for '{req_obj.item.title}'. Contact details are now unlocked!")
        elif action == 'reject':
            req_obj.status = 'rejected'
            req_obj.seller_response_note = response_note
            req_obj.save()
            messages.info(request, f"You declined the request for '{req_obj.item.title}'.")

    return redirect('marketplace:incoming_requests')


# =========================================================================
# CANCEL REQUEST
# =========================================================================
@login_required
def cancel_request_view(request, pk):
    """
    Allows a buyer to cancel a request they sent if it is still pending.
    """
    req_obj = get_object_or_404(TransactionRequest, pk=pk)

    if req_obj.buyer != request.user:
        messages.error(request, "Permission denied.")
        return redirect('marketplace:my_requests')

    if req_obj.status == 'pending':
        req_obj.status = 'cancelled'
        req_obj.save()
        messages.info(request, "Your request was cancelled.")
    else:
        messages.warning(request, f"Cannot cancel a request that is already {req_obj.status}.")

    return redirect('marketplace:my_requests')


# =========================================================================
# COMPLETE TRANSACTION
# =========================================================================
@login_required
def complete_transaction_view(request, pk):
    """
    Marks an accepted request as 'completed' once the in-person meeting
    and item handover is finished on campus.
    STRICT SECURITY: Only the item seller can mark a deal completed.
    Automatically marks the item as is_available=0 (Sold/Rented/Exchanged).
    """
    req_obj = get_object_or_404(TransactionRequest, pk=pk)

    # Security: Only the seller can mark the deal as completed
    if request.user != req_obj.seller:
        messages.error(request, "Permission denied: Only the seller can mark a deal as completed.")
        return redirect('marketplace:my_requests' if request.user == req_obj.buyer else 'marketplace:incoming_requests')

    if req_obj.status != 'accepted':
        messages.warning(request, "Only accepted requests can be marked as completed.")
        return redirect('marketplace:incoming_requests')

    if request.method == 'POST':
        req_obj.status = 'completed'
        req_obj.save()

        # Update item availability so it no longer appears in public catalog
        req_obj.item.is_available = 0
        req_obj.item.save()

        # If it was an exchange proposal, mark the offered item as unavailable as well
        if req_obj.offered_item:
            req_obj.offered_item.is_available = 0
            req_obj.offered_item.save()

        messages.success(request, f"Deal completed! Item marked as {req_obj.request_type.capitalize()}ed.")

    return redirect('marketplace:incoming_requests')


# =========================================================================
# SUBMIT REVIEW & RATING
# =========================================================================
@login_required
def submit_review_view(request, pk):
    """
    Allows a buyer to rate and review the seller (1-5 stars)
    after a transaction has been successfully completed.
    Enforces 1 review per transaction and blocks self-reviews.
    """
    req_obj = get_object_or_404(TransactionRequest, pk=pk)

    # Security check: Only the buyer can review the seller in this transaction
    if req_obj.buyer != request.user:
        messages.error(request, "Permission denied: Only the buyer can submit a review for this deal.")
        return redirect('marketplace:my_requests')

    if req_obj.status != 'completed':
        messages.warning(request, "You can only review after the transaction has been completed.")
        return redirect('marketplace:my_requests')

    # Check if already reviewed
    if hasattr(req_obj, 'review'):
        messages.info(request, "You have already reviewed this transaction.")
        return redirect('marketplace:my_requests')

    if request.method == 'POST':
        try:
            rating_val = int(request.POST.get('rating', 5))
            if not (1 <= rating_val <= 5):
                rating_val = 5
        except (ValueError, TypeError):
            rating_val = 5

        comment = request.POST.get('comment', '').strip()

        Review.objects.create(
            request=req_obj,
            reviewer=request.user,
            reviewed_user=req_obj.seller,
            rating=rating_val,
            comment=comment
        )

        messages.success(request, "Thank you! Your rating and feedback have been shared.")
        return redirect('marketplace:my_requests')

    return redirect('marketplace:my_requests')


# =========================================================================
# PUBLIC STUDENT PROFILE
# =========================================================================
def public_profile_view(request, pk):
    """
    Displays the public profile of a student.
    Shows name, department, course, join date, average rating,
    completed transactions count, and their other active listings.
    Protects private contact information (phone, email, reg no).
    """
    target_user = get_object_or_404(User, pk=pk)
    profile = StudentProfile.objects.filter(user=target_user).first()

    # Active listings by this student
    active_listings = Item.objects.filter(seller=target_user, is_available=1).order_by('-created_at')

    # Reviews received
    reviews = Review.objects.filter(reviewed_user=target_user).select_related('reviewer').order_by('-created_at')
    
    # Review stats
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg']
    avg_rating_display = round(avg_rating, 1) if avg_rating else None
    review_count = reviews.count()

    # Completed deals count
    completed_deals_count = TransactionRequest.objects.filter(
        seller=target_user,
        status='completed'
    ).count()

    context = {
        'target_user': target_user,
        'profile': profile,
        'active_listings': active_listings,
        'reviews': reviews,
        'avg_rating': avg_rating_display,
        'review_count': review_count,
        'completed_deals_count': completed_deals_count,
    }
    return render(request, 'marketplace/public_profile.html', context)


# =========================================================================
# STUDENT DASHBOARD
# =========================================================================
@login_required
def student_dashboard_view(request):
    """
    Central hub for the logged-in student summarizing their marketplace activity:
    listings, pending requests, completed deals, and recent actions.
    """
    user = request.user
    profile = StudentProfile.objects.filter(user=user).first()

    # Metrics
    my_listings = Item.objects.filter(seller=user).order_by('-created_at')
    active_listings_count = my_listings.filter(is_available=1).count()

    incoming_requests = TransactionRequest.objects.filter(seller=user).select_related('item', 'buyer').order_by('-created_at')
    pending_incoming_count = incoming_requests.filter(status='pending').count()

    sent_requests = TransactionRequest.objects.filter(buyer=user).select_related('item', 'seller').order_by('-created_at')
    pending_sent_count = sent_requests.filter(status='pending').count()

    completed_deals_count = TransactionRequest.objects.filter(
        status='completed'
    ).filter(
        models.Q(buyer=user) | models.Q(seller=user)
    ).count()

    items_sold_count = TransactionRequest.objects.filter(
        seller=user,
        status='completed'
    ).count()

    items_purchased_count = TransactionRequest.objects.filter(
        buyer=user,
        status='completed'
    ).count()

    # Reviews received
    reviews_received = Review.objects.filter(reviewed_user=user).select_related('reviewer').order_by('-created_at')
    avg_rating = reviews_received.aggregate(Avg('rating'))['rating__avg']
    avg_rating_display = round(avg_rating, 1) if avg_rating else None

    context = {
        'profile': profile,
        'active_listings_count': active_listings_count,
        'total_listings_count': my_listings.count(),
        'pending_incoming_count': pending_incoming_count,
        'pending_sent_count': pending_sent_count,
        'completed_deals_count': completed_deals_count,
        'items_sold_count': items_sold_count,
        'items_purchased_count': items_purchased_count,
        'avg_rating': avg_rating_display,
        'review_count': reviews_received.count(),
        'recent_incoming': incoming_requests[:3],
        'recent_sent': sent_requests[:3],
        'recent_listings': my_listings[:3],
    }
    return render(request, 'marketplace/student_dashboard.html', context)


# =========================================================================
# PURCHASE HISTORY & SALES HISTORY
# =========================================================================
@login_required
def purchase_history_view(request):
    """
    Displays the student's complete purchase/rental/exchange acquisition history:
    all completed transaction requests where the student was the buyer.
    """
    purchases = TransactionRequest.objects.filter(
        buyer=request.user,
        status='completed'
    ).select_related('item', 'seller', 'review').order_by('-updated_at')

    context = {
        'purchases': purchases,
        'purchases_count': purchases.count(),
    }
    return render(request, 'marketplace/purchase_history.html', context)


@login_required
def sales_history_view(request):
    """
    Displays the student's complete sales/rental/exchange fulfillment history:
    all completed transaction requests where the student was the seller.
    """
    sales = TransactionRequest.objects.filter(
        seller=request.user,
        status='completed'
    ).select_related('item', 'buyer', 'review').order_by('-updated_at')

    context = {
        'sales': sales,
        'sales_count': sales.count(),
    }
    return render(request, 'marketplace/sales_history.html', context)


# =========================================================================
# CONTACT US VIEW
# =========================================================================
def contact_view(request):
    """
    Renders the official UniMart admin contact information page.
    """
    return render(request, 'marketplace/contact.html')


# =========================================================================
# EDIT MY PROFILE
# =========================================================================
@login_required
def edit_my_profile_view(request):
    """
    Allows a student to update permitted details (phone number, department, course, full name).
    Keeps 7-digit registration number safely read-only/locked.
    """
    profile = StudentProfile.objects.filter(user=request.user).first()

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        phone_number = request.POST.get('phone_number', '').strip()
        department = request.POST.get('department', '').strip()
        course = request.POST.get('course', '').strip()

        # Validation
        if len(phone_number) != 10 or not phone_number.isdigit():
            messages.error(request, "Phone number must be exactly 10 digits.")
            return render(request, 'marketplace/edit_profile.html', {'profile': profile})

        if not full_name:
            messages.error(request, "Full name cannot be blank.")
            return render(request, 'marketplace/edit_profile.html', {'profile': profile})

        if profile:
            # Handle photo removal if requested
            if request.POST.get('remove_picture') == '1':
                profile.profile_picture = None

            # Handle photo upload
            pic_file = request.FILES.get('profile_picture')
            if pic_file:
                ext = os.path.splitext(pic_file.name)[1].lower()
                if ext not in ['.jpg', '.jpeg', '.png', '.webp']:
                    messages.error(request, "Invalid image format. Allowed formats: JPG, PNG, WebP.")
                    return render(request, 'marketplace/edit_profile.html', {'profile': profile})
                if pic_file.size > 2 * 1024 * 1024:
                    messages.error(request, "Profile picture size must not exceed 2MB.")
                    return render(request, 'marketplace/edit_profile.html', {'profile': profile})

                upload_dir = os.path.join(settings.MEDIA_ROOT, 'profiles')
                os.makedirs(upload_dir, exist_ok=True)
                unique_filename = f"{uuid.uuid4().hex[:10]}_{pic_file.name.replace(' ', '_')}"
                saved_path = os.path.join(upload_dir, unique_filename)
                with open(saved_path, 'wb+') as destination:
                    for chunk in pic_file.chunks():
                        destination.write(chunk)
                profile.profile_picture = f"/media/profiles/{unique_filename}"

            profile.full_name = full_name
            profile.phone_number = phone_number
            profile.department = department
            profile.course = course
            profile.save()

            # Also sync first_name in User model
            request.user.first_name = full_name
            request.user.save()

            messages.success(request, "Your profile details have been updated successfully!")
            return redirect('marketplace:student_dashboard')

    return render(request, 'marketplace/edit_profile.html', {'profile': profile})


# =========================================================================
# STAFF ADMIN DASHBOARD (STAFF ONLY)
# =========================================================================
@login_required
def staff_admin_dashboard_view(request):
    """
    Restricted to university staff/administrators (is_staff=True).
    Provides high-level platform health, user statistics, and activity.
    """
    if not request.user.is_staff:
        messages.error(request, "Access restricted: University staff / administrator privileges required.")
        return redirect('marketplace:home')

    total_students = User.objects.filter(is_staff=False).count()
    active_students = User.objects.filter(is_staff=False, is_active=True).count()
    suspended_students = total_students - active_students

    total_listings = Item.objects.count()
    active_listings = Item.objects.filter(is_available=1).count()

    total_requests = TransactionRequest.objects.count()
    completed_transactions = TransactionRequest.objects.filter(status='completed').count()

    recent_students = StudentProfile.objects.select_related('user').order_by('-user__date_joined')[:5]
    recent_listings = Item.objects.select_related('seller', 'category').order_by('-created_at')[:5]
    recent_deals = TransactionRequest.objects.filter(
        status='completed'
    ).select_related('item', 'seller', 'buyer', 'review').order_by('-updated_at')[:10]

    context = {
        'total_students': total_students,
        'active_students': active_students,
        'suspended_students': suspended_students,
        'total_listings': total_listings,
        'active_listings': active_listings,
        'total_requests': total_requests,
        'completed_transactions': completed_transactions,
        'recent_students': recent_students,
        'recent_listings': recent_listings,
        'recent_deals': recent_deals,
    }
    return render(request, 'marketplace/admin/dashboard.html', context)


# =========================================================================
# STAFF ADMIN: STUDENT MANAGEMENT
# =========================================================================
@login_required
def staff_admin_students_view(request):
    """
    Staff tool to view all registered students, search by reg no / name,
    and toggle account suspension.
    """
    if not request.user.is_staff:
        messages.error(request, "Access restricted.")
        return redirect('marketplace:home')

    query = request.GET.get('q', '').strip()
    profiles = StudentProfile.objects.select_related('user').order_by('-user__date_joined')

    if query:
        profiles = profiles.filter(
            models.Q(full_name__icontains=query) |
            models.Q(registration_number__icontains=query) |
            models.Q(university_email__icontains=query)
        )

    context = {
        'profiles': profiles,
        'query': query,
    }
    return render(request, 'marketplace/admin/students.html', context)


# =========================================================================
# STAFF ADMIN: TOGGLE STUDENT SUSPENSION
# =========================================================================
@login_required
def staff_admin_toggle_student_view(request, pk):
    """
    Toggles is_active on a student user (suspend or reactivate).
    """
    if not request.user.is_staff:
        messages.error(request, "Access restricted.")
        return redirect('marketplace:home')

    target_user = get_object_or_404(User, pk=pk)

    # Protect against self-suspension or suspending other staff
    if target_user.is_staff:
        messages.warning(request, "Cannot suspend an administrator account.")
        return redirect('marketplace:staff_admin_students')

    if target_user.is_active:
        target_user.is_active = False
        messages.info(request, f"Student {target_user.username} has been SUSPENDED.")
    else:
        target_user.is_active = True
        messages.success(request, f"Student {target_user.username} has been REACTIVATED.")

    target_user.save()
    return redirect('marketplace:staff_admin_students')


# =========================================================================
# STAFF ADMIN: LISTING MANAGEMENT
# =========================================================================
@login_required
def staff_admin_listings_view(request):
    """
    Staff tool to browse all listings across the campus, filter by status,
    and remove/deactivate inappropriate or fraudulent listings.
    """
    if not request.user.is_staff:
        messages.error(request, "Access restricted.")
        return redirect('marketplace:home')

    query = request.GET.get('q', '').strip()
    listings = Item.objects.select_related('seller', 'category').order_by('-created_at')

    if query:
        listings = listings.filter(title__icontains=query)

    context = {
        'listings': listings,
        'query': query,
    }
    return render(request, 'marketplace/admin/listings.html', context)


# =========================================================================
# STAFF ADMIN: TOGGLE LISTING REMOVAL
# =========================================================================
@login_required
def staff_admin_toggle_listing_view(request, pk):
    """
    Toggles is_available on an item as an admin moderation action.
    """
    if not request.user.is_staff:
        messages.error(request, "Access restricted.")
        return redirect('marketplace:home')

    item = get_object_or_404(Item, pk=pk)

    if item.is_available == 1:
        item.is_available = 0
        messages.info(request, f"Listing '{item.title}' was REMOVED / deactivated by admin moderation.")
    else:
        item.is_available = 1
        messages.success(request, f"Listing '{item.title}' was RESTORED to public view.")

    item.save()
    return redirect('marketplace:staff_admin_listings')

