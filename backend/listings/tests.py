
from datetime import timedelta
from decimal import Decimal

from django.test import TestCase, TransactionTestCase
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


class CharityAllocationTests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.charity = User.objects.create_user(
            username="charity_test",
            email="charity_test@example.com",
            password="TestPassword123!",
            role=User.Role.CHARITY
        )

        self.charity2 = User.objects.create_user(
            username="charity_test2",
            email="charity_test2@example.com",
            password="TestPassword123!",
            role=User.Role.CHARITY
        )

        self.vendor = User.objects.create_user(
            username="vendor_test",
            email="vendor_test@example.com",
            password="TestPassword123!",
            role=User.Role.VENDOR
        )

        self.buyer = User.objects.create_user(
            username="buyer_test",
            email="buyer_test@example.com",
            password="TestPassword123!",
            role=User.Role.BUYER
        )

        self.listing = FoodListing.objects.create(
            vendor=self.vendor,
            name="Fresh Bread",
            description="Fresh bakery bread",
            quantity=10,
            original_price=Decimal("500.00"),
            current_price=Decimal("500.00"),
            expiry_date=timezone.now() + timedelta(hours=1)
        )

        self.url = (
            f"/api/listings/charity/{self.listing.id}/allocate/"
        )

    def test_charity_can_allocate_listing(self):
        self.client.force_authenticate(user=self.charity)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            CharityAllocation.objects.filter(
                listing=self.listing,
                charity=self.charity
            ).exists()
        )

    def test_vendor_cannot_allocate_listing(self):
        self.client.force_authenticate(user=self.vendor)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 403)

    def test_buyer_cannot_allocate_listing(self):
        self.client.force_authenticate(user=self.buyer)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 403)

    def test_listing_cannot_be_allocated_twice(self):
        CharityAllocation.objects.create(
            listing=self.listing,
            charity=self.charity
        )

        self.client.force_authenticate(user=self.charity2)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 400)

    def test_buyer_claimed_listing_cannot_be_allocated(self):
        Claim.objects.create(
            listing=self.listing,
            buyer=self.buyer
        )

        self.client.force_authenticate(user=self.charity)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 400)

    def test_listing_outside_charity_window_cannot_be_allocated(self):
        self.listing.expiry_date = (
            timezone.now() + timedelta(hours=5)
        )
        self.listing.save()

        self.client.force_authenticate(user=self.charity)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 400)

    def test_expired_listing_cannot_be_allocated(self):
        self.listing.expiry_date = (
            timezone.now() - timedelta(hours=1)
        )
        self.listing.save()

        self.client.force_authenticate(user=self.charity)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 400)


import threading
from django.db import close_old_connections
from django.test import TransactionTestCase


class CharityAllocationConcurrencyTests(TransactionTestCase):

    reset_sequences = True

    def setUp(self):
        self.vendor = User.objects.create_user(
            username="concurrent_vendor",
            email="concurrent_vendor@example.com",
            password="TestPassword123!",
            role=User.Role.VENDOR
        )

        self.charity1 = User.objects.create_user(
            username="concurrent_charity1",
            email="concurrent_charity1@example.com",
            password="TestPassword123!",
            role=User.Role.CHARITY
        )

        self.charity2 = User.objects.create_user(
            username="concurrent_charity2",
            email="concurrent_charity2@example.com",
            password="TestPassword123!",
            role=User.Role.CHARITY
        )

        self.listing = FoodListing.objects.create(
            vendor=self.vendor,
            name="Concurrent Test Bread",
            description="Bread for concurrency testing",
            quantity=10,
            original_price=Decimal("500.00"),
            current_price=Decimal("500.00"),
            expiry_date=timezone.now() + timedelta(hours=1)
        )

    def test_two_charities_cannot_allocate_same_listing(self):
        results = []
        errors = []
        barrier = threading.Barrier(2)

        def allocate(charity_id):
            close_old_connections()

            try:
                client = APIClient()
                charity = User.objects.get(id=charity_id)
                client.force_authenticate(user=charity)

                barrier.wait(timeout=10)

                response = client.post(
                    f"/api/listings/charity/{self.listing.id}/allocate/"
                )

                results.append(response.status_code)

            except Exception as exc:
                errors.append(str(exc))

            finally:
                close_old_connections()

        threads = [
            threading.Thread(
                target=allocate,
                args=(self.charity1.id,)
            ),
            threading.Thread(
                target=allocate,
                args=(self.charity2.id,)
            ),
        ]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join(timeout=20)

        self.assertFalse(
            any(thread.is_alive() for thread in threads),
            "A concurrency test thread did not finish."
        )
        self.assertEqual(errors, [])
        self.assertEqual(results.count(201), 1)
        self.assertEqual(results.count(400), 1)
        self.assertEqual(
            CharityAllocation.objects.filter(
                listing=self.listing
            ).count(),
            1
        )


class BuyerClaimConcurrencyTests(TransactionTestCase):

    reset_sequences = True

    def setUp(self):
        self.vendor = User.objects.create_user(
            username="claim_vendor",
            email="claim_vendor@example.com",
            password="TestPassword123!",
            role=User.Role.VENDOR
        )

        self.buyer1 = User.objects.create_user(
            username="concurrent_buyer1",
            email="concurrent_buyer1@example.com",
            password="TestPassword123!",
            role=User.Role.BUYER
        )

        self.buyer2 = User.objects.create_user(
            username="concurrent_buyer2",
            email="concurrent_buyer2@example.com",
            password="TestPassword123!",
            role=User.Role.BUYER
        )

        self.listing = FoodListing.objects.create(
            vendor=self.vendor,
            name="Concurrent Test Apples",
            description="Apples for concurrency testing",
            quantity=10,
            original_price=Decimal("1000.00"),
            current_price=Decimal("1000.00"),
            expiry_date=timezone.now() + timedelta(hours=20)
        )

    def test_two_buyers_cannot_claim_same_listing(self):
        results = []
        errors = []
        barrier = threading.Barrier(2)

        def claim(buyer_id):
            close_old_connections()

            try:
                client = APIClient()
                buyer = User.objects.get(id=buyer_id)
                client.force_authenticate(user=buyer)

                barrier.wait(timeout=10)

                response = client.post(
                    f"/api/listings/{self.listing.id}/claim/"
                )

                results.append(response.status_code)

            except Exception as exc:
                errors.append(str(exc))

            finally:
                close_old_connections()

        threads = [
            threading.Thread(
                target=claim,
                args=(self.buyer1.id,)
            ),
            threading.Thread(
                target=claim,
                args=(self.buyer2.id,)
            ),
        ]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join(timeout=20)

        self.assertFalse(
            any(thread.is_alive() for thread in threads),
            "A concurrency test thread did not finish."
        )
        self.assertEqual(errors, [])
        self.assertEqual(results.count(201), 1)
        self.assertEqual(results.count(400), 1)
        self.assertEqual(
            Claim.objects.filter(listing=self.listing).count(),
            1
        )
