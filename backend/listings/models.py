
from decimal import Decimal

from django.db import models
from django.conf import settings
from django.utils import timezone


class FoodListing(models.Model):
    class Category(models.TextChoices):
        FRUITS = 'FRUITS', 'Fruits'
        VEGETABLES = 'VEGETABLES', 'Vegetables'
        BAKERY = 'BAKERY', 'Bakery'
        DAIRY = 'DAIRY', 'Dairy'
        MEALS = 'MEALS', 'Prepared Meals'
        SNACKS = 'SNACKS', 'Snacks'
        MEAT = 'MEAT', 'Meat'
        SEAFOOD = 'SEAFOOD', 'Seafood'
        OTHER = 'OTHER', 'Other'

    vendor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='food_listings'
    )

    name = models.CharField(max_length=255)
    description = models.TextField()
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.OTHER
    )
    image = models.ImageField(
        upload_to='food_listings/',
        blank=True,
        null=True
    )
    quantity = models.PositiveIntegerField()

    original_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    current_price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    expiry_date = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    def calculate_current_price(self):
        remaining_time = self.expiry_date - timezone.now()
        hours_remaining = remaining_time.total_seconds() / 3600

        if hours_remaining <= 2:
            discount = Decimal("0.50")
        elif hours_remaining <= 6:
            discount = Decimal("0.40")
        elif hours_remaining <= 12:
            discount = Decimal("0.25")
        elif hours_remaining <= 24:
            discount = Decimal("0.10")
        else:
            discount = Decimal("0.00")

        reduced_price = self.original_price * (
            Decimal("1.00") - discount
        )

        minimum_price = self.original_price * Decimal("0.50")

        return max(reduced_price, minimum_price)

class Claim(models.Model):
    listing = models.OneToOneField(
        FoodListing,
        on_delete=models.CASCADE,
        related_name='claim'
    )

    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='food_claims'
    )

    claimed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.listing.name} claimed by {self.buyer.username}"


class CharityAllocation(models.Model):
    listing = models.OneToOneField(
        FoodListing,
        on_delete=models.CASCADE,
        related_name='charity_allocation'
    )

    charity = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='charity_allocations'
    )

    allocated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.listing.name} allocated to {self.charity.username}"