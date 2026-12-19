
from datetime import timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions

from drf_spectacular.utils import extend_schema, OpenApiResponse

from .models import FoodListing, Claim, CharityAllocation
from .serializers import FoodListingSerializer


CHARITY_WINDOW = timedelta(hours=2)


class FoodListingListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        responses={200: FoodListingSerializer(many=True)}
    )
    def get(self, request):
        now = timezone.now()
        charity_deadline = now + CHARITY_WINDOW

        # Regular buyers only see food with more than 2 hours remaining.
        listings = FoodListing.objects.filter(
            expiry_date__gt=charity_deadline
        ).exclude(
            claim__isnull=False
        ).exclude(
            charity_allocation__isnull=False
        ).order_by('expiry_date')

        serializer = FoodListingSerializer(listings, many=True)
        return Response(serializer.data)

    @extend_schema(
        request=FoodListingSerializer,
        responses={
            201: FoodListingSerializer,
            400: OpenApiResponse(description="Invalid listing data.")
        }
    )
    def post(self, request):
        if request.user.role != 'VENDOR':
            return Response(
                {"error": "Only Vendors can create food listings."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = FoodListingSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save(vendor=request.user)
            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class ClaimListingView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=None,
        responses={
            201: OpenApiResponse(
                description="Food listing claimed successfully."
            ),
            400: OpenApiResponse(
                description="Listing expired, entered charity pool, or was already claimed."
            ),
            403: OpenApiResponse(
                description="Only Buyers can claim food."
            )
        }
    )
    def post(self, request, listing_id):
        if request.user.role != 'BUYER':
            return Response(
                {"error": "Only Buyers can claim food listings."},
                status=status.HTTP_403_FORBIDDEN
            )

        with transaction.atomic():
            listing = get_object_or_404(
                FoodListing.objects.select_for_update(),
                id=listing_id
            )

            now = timezone.now()
            remaining_time = listing.expiry_date - now

            if remaining_time.total_seconds() <= 0:
                return Response(
                    {"error": "This food listing has expired."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Once the listing enters its final 2 hours,
            # it belongs to the charity pool.
            if remaining_time <= CHARITY_WINDOW:
                return Response(
                    {
                        "error": (
                            "This listing is now available "
                            "for charities and cannot be claimed by buyers."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            if Claim.objects.filter(listing=listing).exists():
                return Response(
                    {"error": "This food listing has already been claimed."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if CharityAllocation.objects.filter(listing=listing).exists():
                return Response(
                    {"error": "This listing has already been allocated to a charity."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            listing.current_price = listing.calculate_current_price()
            listing.save(update_fields=['current_price', 'updated_at'])

            claim = Claim.objects.create(
                listing=listing,
                buyer=request.user
            )

        return Response(
            {
                "message": "Food listing claimed successfully.",
                "listing": listing.name,
                "current_price": str(listing.current_price),
                "claimed_at": claim.claimed_at,
            },
            status=status.HTTP_201_CREATED
        )


class CharityListingView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        responses={200: FoodListingSerializer(many=True)}
    )
    def get(self, request):
        if request.user.role != 'CHARITY':
            return Response(
                {"error": "Only Charities can access these listings."},
                status=status.HTTP_403_FORBIDDEN
            )

        now = timezone.now()
        charity_deadline = now + CHARITY_WINDOW

        # The charity pool is automatically determined by expiry time.
        listings = FoodListing.objects.filter(
            expiry_date__gt=now,
            expiry_date__lte=charity_deadline
        ).exclude(
            claim__isnull=False
        ).exclude(
            charity_allocation__isnull=False
        ).order_by('expiry_date')

        serializer = FoodListingSerializer(listings, many=True)
        return Response(serializer.data)


class CharityAllocationView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=None,
        responses={
            201: OpenApiResponse(
                description="Food successfully claimed by charity."
            ),
            400: OpenApiResponse(
                description="Food is expired, outside charity window, or already claimed."
            ),
            403: OpenApiResponse(
                description="Only Charities can claim food."
            )
        }
    )
    def post(self, request, listing_id):
        if request.user.role != 'CHARITY':
            return Response(
                {"error": "Only Charities can claim food from the charity pool."},
                status=status.HTTP_403_FORBIDDEN
            )

        with transaction.atomic():
            listing = get_object_or_404(
                FoodListing.objects.select_for_update(),
                id=listing_id
            )

            now = timezone.now()
            remaining_time = listing.expiry_date - now

            if remaining_time.total_seconds() <= 0:
                return Response(
                    {"error": "This food listing has expired."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if remaining_time > CHARITY_WINDOW:
                return Response(
                    {
                        "error": (
                            "This listing is not yet available "
                            "in the charity pool."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            if Claim.objects.filter(listing=listing).exists():
                return Response(
                    {"error": "This listing has already been claimed by a buyer."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if CharityAllocation.objects.filter(listing=listing).exists():
                return Response(
                    {"error": "Another charity has already claimed this listing."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            allocation = CharityAllocation.objects.create(
                listing=listing,
                charity=request.user
            )

        return Response(
            {
                "message": "Food successfully claimed from the charity pool.",
                "listing": listing.name,
                "charity": request.user.username,
                "allocated_at": allocation.allocated_at,
            },
            status=status.HTTP_201_CREATED
        )

class VendorMyListingsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        responses={200: FoodListingSerializer(many=True)}
    )
    def get(self, request):
        if request.user.role != 'VENDOR':
            return Response(
                {"error": "Only Vendors can view their own listings."},
                status=status.HTTP_403_FORBIDDEN
            )

        listings = FoodListing.objects.filter(
            vendor=request.user
        ).order_by('-created_at')

        serializer = FoodListingSerializer(listings, many=True)

        return Response(serializer.data, status=status.HTTP_200_OK)


class BuyerMyClaimsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        responses={
            200: OpenApiResponse(
                description="List of food listings claimed by the buyer."
            ),
            403: OpenApiResponse(
                description="Only Buyers can view their claims."
            )
        }
    )
    def get(self, request):
        if request.user.role != 'BUYER':
            return Response(
                {"error": "Only Buyers can view their claims."},
                status=status.HTTP_403_FORBIDDEN
            )

        claims = Claim.objects.filter(
            buyer=request.user
        ).select_related(
            'listing'
        ).order_by('-claimed_at')

        data = []

        for claim in claims:
            listing_data = FoodListingSerializer(claim.listing).data
            listing_data['claimed_at'] = claim.claimed_at
            data.append(listing_data)

        return Response(data, status=status.HTTP_200_OK)

