from django.db import models
from django.contrib.auth.models import User


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, db_column='user_id')
    full_name = models.CharField(max_length=150)
    university_email = models.EmailField(unique=True)
    registration_number = models.CharField(max_length=7, unique=True)
    phone_number = models.CharField(max_length=10)
    department = models.CharField(max_length=150)
    course = models.CharField(max_length=150)
    profile_picture = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'student_profile'

    def __str__(self):
        return f"{self.full_name} ({self.registration_number})"

    @property
    def has_profile_picture(self):
        return bool(self.profile_picture and self.profile_picture.strip())


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        managed = False
        db_table = 'category'

    def __str__(self):
        return self.name


class Item(models.Model):
    CONDITION_CHOICES = [
        ('New', 'New'),
        ('Like New', 'Like New'),
        ('Good', 'Good'),
        ('Fair', 'Fair'),
    ]

    LISTING_TYPE_CHOICES = [
        ('buy', 'Buy'),
        ('rent', 'Rent'),
        ('exchange', 'Exchange'),
    ]

    seller = models.ForeignKey(User, on_delete=models.CASCADE, db_column='seller_id')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, db_column='category_id')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    listing_type = models.CharField(max_length=20, choices=LISTING_TYPE_CHOICES)
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    rent_duration = models.CharField(max_length=50, blank=True, null=True)
    exchange_for = models.CharField(max_length=200, blank=True, null=True)
    image = models.CharField(max_length=255, blank=True, null=True)
    is_available = models.IntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'item'

    def __str__(self):
        return f"{self.title} ({self.listing_type})"


class ItemImage(models.Model):
    item = models.ForeignKey(Item, on_delete=models.CASCADE, db_column='item_id', related_name='images')
    image_path = models.CharField(max_length=255)

    class Meta:
        managed = False
        db_table = 'item_image'

    def __str__(self):
        return f"Image for {self.item.title}"


class TransactionRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]

    REQUEST_TYPE_CHOICES = [
        ('buy', 'Buy'),
        ('rent', 'Rent'),
        ('exchange', 'Exchange'),
    ]

    item = models.ForeignKey(Item, on_delete=models.CASCADE, db_column='item_id', related_name='requests')
    buyer = models.ForeignKey(User, on_delete=models.CASCADE, db_column='buyer_id', related_name='sent_requests')
    seller = models.ForeignKey(User, on_delete=models.CASCADE, db_column='seller_id', related_name='received_requests')
    request_type = models.CharField(max_length=20, choices=REQUEST_TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    proposed_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    rental_start_date = models.DateField(null=True, blank=True)
    rental_end_date = models.DateField(null=True, blank=True)
    offered_item = models.ForeignKey(
        Item,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='offered_item_id',
        related_name='exchange_proposals'
    )

    message = models.TextField(blank=True, null=True)
    seller_response_note = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        managed = False
        db_table = 'transaction_request'

    def __str__(self):
        return f"{self.request_type.capitalize()} Request #{self.id} on '{self.item.title}' by {self.buyer.username}"


class Review(models.Model):
    request = models.OneToOneField(TransactionRequest, on_delete=models.CASCADE, db_column='request_id', related_name='review')
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, db_column='reviewer_id', related_name='reviews_given')
    reviewed_user = models.ForeignKey(User, on_delete=models.CASCADE, db_column='reviewed_user_id', related_name='reviews_received')
    rating = models.IntegerField()
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False
        db_table = 'review'

    def __str__(self):
        return f"Review ({self.rating}★) by {self.reviewer.username} for {self.reviewed_user.username}"
