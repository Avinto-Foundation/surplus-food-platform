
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


class FoodListingListCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        responses={200: FoodListingSerializer(many=True)}
    )
    def get(self, request):
        listings = FoodListing.objects.filter(
            expiry_date__gt=timezone.now()
        ).exclude(
            claim__isnull=False
        ).exclude(
            charity_allocation__isnull=False
        ).order_by('expiry_date')

        serializer = FoodListingSerializer(
            listings,
            many=True
        )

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
                description="Listing expired, already claimed, or allocated to charity."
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

            if listing.expiry_date <= timezone.now():
                return Response(
                    {"error": "This food listing has expired."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if Claim.objects.filter(listing=listing).exists():
                return Response(
                    {"error": "This food listing has already been claimed."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if CharityAllocation.objects.filter(listing=listing).exists():
                return Response(
                    {
                        "error": (
                            "This food listing has already been "
                            "allocated to a Charity."
                        )
                    },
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
        allocation_deadline = now + timedelta(hours=2)

        listings = FoodListing.objects.filter(
            expiry_date__gt=now,
            expiry_date__lte=allocation_deadline
        ).exclude(
            claim__isnull=False
        ).exclude(
            charity_allocation__isnull=False
        ).order_by('expiry_date')

        serializer = FoodListingSerializer(
            listings,
            many=True
        )

        return Response(serializer.data)


class CharityAllocationView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=None,
        responses={
            201: OpenApiResponse(
                description="Food successfully allocated to charity."
            ),
            400: OpenApiResponse(
                description=(
                    "Food is expired, outside the allocation window, "
                    "already claimed, or already allocated."
                )
            ),
            403: OpenApiResponse(
                description="Only Charities can allocate food."
            ),
        }
    )
    def post(self, request, listing_id):
        if request.user.role != 'CHARITY':
            return Response(
                {"error": "Only Charities can allocate food."},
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

            if remaining_time > timedelta(hours=2):
                return Response(
                    {
                        "error": (
                            "This listing is not yet eligible "
                            "for charity allocation."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            if Claim.objects.filter(listing=listing).exists():
                return Response(
                    {
                        "error": (
                            "This listing has already been "
                            "claimed by a Buyer."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            if CharityAllocation.objects.filter(listing=listing).exists():
                return Response(
                    {
                        "error": (
                            "This listing has already been "
                            "allocated to a Charity."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            allocation = CharityAllocation.objects.create(
                listing=listing,
                charity=request.user
            )

        return Response(
            {
                "message": "Food successfully allocated to charity.",
                "listing": listing.name,
                "charity": request.user.username,
                "allocated_at": allocation.allocated_at,
            },
            status=status.HTTP_201_CREATED
        )
