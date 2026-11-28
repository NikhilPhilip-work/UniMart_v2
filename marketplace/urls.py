from django.urls import path
from . import views

app_name = 'marketplace'

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    # Asynchronous Fetch API Live Search Endpoint
    path('api/search/suggestions/', views.search_suggestions_api, name='search_suggestions_api'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    # Dedicated Buy, Rent & Exchange Hub routes
    path('buy/', views.buy_hub_view, name='buy'),
    path('rent/', views.rent_hub_view, name='rent'),
    path('exchange/', views.exchange_hub_view, name='exchange'),
    path('marketplace/', views.buy_hub_view, name='marketplace'),  # backward-compatibility
    path('item/<int:pk>/', views.item_detail_view, name='item_detail'),
    # Add listing route
    path('list-item/', views.list_item_view, name='list_item'),
    # My Listings & Edit/Toggle/Delete routes
    path('my-listings/', views.my_listings_view, name='my_listings'),
    path('item/<int:pk>/edit/', views.edit_item_view, name='edit_item'),
    path('item/<int:pk>/toggle-status/', views.toggle_item_status_view, name='toggle_item_status'),
    path('item/<int:pk>/delete/', views.delete_item_view, name='delete_item'),
    # Requests routes
    path('item/<int:pk>/request/', views.create_request_view, name='create_request'),
    path('requests/my-requests/', views.my_requests_view, name='my_requests'),
    path('requests/incoming/', views.incoming_requests_view, name='incoming_requests'),
    path('requests/<int:pk>/respond/', views.respond_request_view, name='respond_request'),
    path('requests/<int:pk>/cancel/', views.cancel_request_view, name='cancel_request'),
    # Transaction Completion, Reviews & Public Profile routes
    path('requests/<int:pk>/complete/', views.complete_transaction_view, name='complete_transaction'),
    path('requests/<int:pk>/review/', views.submit_review_view, name='submit_review'),
    path('profile/<int:pk>/', views.public_profile_view, name='public_profile'),
    # Student Dashboard & Profile Edit
    path('dashboard/', views.student_dashboard_view, name='student_dashboard'),
    path('dashboard/purchases/', views.purchase_history_view, name='purchase_history'),
    path('dashboard/sales/', views.sales_history_view, name='sales_history'),
    path('my-profile/edit/', views.edit_my_profile_view, name='edit_my_profile'),
    # Contact Us
    path('contact/', views.contact_view, name='contact'),
    # Custom Staff Admin Dashboard
    path('staff-admin/', views.staff_admin_dashboard_view, name='staff_admin_dashboard'),
    path('staff-admin/students/', views.staff_admin_students_view, name='staff_admin_students'),
    path('staff-admin/students/<int:pk>/toggle-suspend/', views.staff_admin_toggle_student_view, name='staff_admin_toggle_student'),
    path('staff-admin/listings/', views.staff_admin_listings_view, name='staff_admin_listings'),
    path('staff-admin/listings/<int:pk>/toggle-active/', views.staff_admin_toggle_listing_view, name='staff_admin_toggle_listing'),
]
