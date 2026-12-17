
from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from users.models import User
from .models import FoodListing, Claim, CharityAllocation


class FoodListingPriceTests(TestCase):

    def setUp(self):
        self.listing = FoodListing(
            name="Fresh Vegetables",
            description="Fresh vegetables",
            quantity=10,
            original_price=Decimal("1000.00"),
            current_price=Decimal("1000.00"),
            expiry_date=timezone.now() + timedelta(hours=30),
        )

    def test_no_discount_more_than_24_hours(self):
        self.listing.expiry_date = timezone.now() + timedelta(hours=30)
        self.assertEqual(
            self.listing.calculate_current_price(),
            Decimal("1000.0000")
        )

    def test_10_percent_discount(self):
        self.listing.expiry_date = timezone.now() + timedelta(hours=20)
        self.assertEqual(
            self.listing.calculate_current_price(),
            Decimal("900.000000")
        )

    def test_25_percent_discount(self):
        self.listing.expiry_date = timezone.now() + timedelta(hours=10)
        self.assertEqual(
            self.listing.calculate_current_price(),
            Decimal("750.000000")
        )

    def test_40_percent_discount(self):
        self.listing.expiry_date = timezone.now() + timedelta(hours=4)
        self.assertEqual(
            self.listing.calculate_current_price(),
            Decimal("600.000000")
        )

    def test_50_percent_discount(self):
        self.listing.expiry_date = timezone.now() + timedelta(hours=1)
        self.assertEqual(
            self.listing.calculate_current_price(),
            Decimal("500.000000")
        )


class ClaimListingTests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.buyer = User.objects.create_user(
            username="buyer1",
            email="buyer1@example.com",
            password="TestPassword123!",
            role=User.Role.BUYER
        )

        self.vendor = User.objects.create_user(
            username="vendor1",
            email="vendor1@example.com",
            password="TestPassword123!",
            role=User.Role.VENDOR
        )

        self.charity = User.objects.create_user(
            username="charity1",
            email="charity1@example.com",
            password="TestPassword123!",
            role=User.Role.CHARITY
        )

        self.listing = FoodListing.objects.create(
            vendor=self.vendor,
            name="Fresh Apples",
            description="Fresh apples",
            quantity=10,
            original_price=Decimal("1000.00"),
            current_price=Decimal("1000.00"),
            expiry_date=timezone.now() + timedelta(hours=20)
        )

        self.url = f"/api/listings/{self.listing.id}/claim/"

    def test_buyer_can_claim_listing(self):
        self.client.force_authenticate(user=self.buyer)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            Claim.objects.filter(listing=self.listing).exists()
        )

    def test_listing_cannot_be_claimed_twice(self):
        self.client.force_authenticate(user=self.buyer)

        first_response = self.client.post(self.url)
        second_response = self.client.post(self.url)

        self.assertEqual(first_response.status_code, 201)
        self.assertEqual(second_response.status_code, 400)

    def test_vendor_cannot_claim_listing(self):
        self.client.force_authenticate(user=self.vendor)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 403)

    def test_expired_listing_cannot_be_claimed(self):
        self.listing.expiry_date = timezone.now() - timedelta(hours=1)
        self.listing.save()

        self.client.force_authenticate(user=self.buyer)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 400)

    def test_unauthenticated_user_cannot_claim(self):
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 401)

    def test_buyer_cannot_claim_charity_allocated_listing(self):
        CharityAllocation.objects.create(
            listing=self.listing,
            charity=self.charity
        )

        self.client.force_authenticate(user=self.buyer)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 400)
        self.assertFalse(
            Claim.objects.filter(listing=self.listing).exists()
        )
