
from rest_framework import generics, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import User
from .serializers import (
    RegisterSerializer,
    UserSerializer,
    CustomTokenObtainPairSerializer,
)

from listings.models import FoodListing, Claim, CharityAllocation
from listings.serializers import FoodListingSerializer


class IsPlatformAdmin(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.ADMIN
        )


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class CustomLoginView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class MeView(generics.RetrieveAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class AdminOverviewView(APIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]

    def get(self, request):
        users = User.objects.all().order_by('-date_joined')
        listings = FoodListing.objects.all().order_by('-created_at')
        claims = Claim.objects.select_related(
            'listing', 'buyer'
        ).all().order_by('-claimed_at')
        allocations = CharityAllocation.objects.select_related(
            'listing', 'charity'
        ).all().order_by('-allocated_at')

        return Response({
            'statistics': {
                'total_users': users.count(),
                'vendors': users.filter(role=User.Role.VENDOR).count(),
                'buyers': users.filter(role=User.Role.BUYER).count(),
                'charities': users.filter(role=User.Role.CHARITY).count(),
                'total_listings': listings.count(),
                'total_claims': claims.count(),
                'total_charity_allocations': allocations.count(),
            },
            'users': UserSerializer(users, many=True).data,
            'listings': FoodListingSerializer(listings, many=True).data,
            'claims': [
                {
                    'id': claim.id,
                    'listing': claim.listing.name,
                    'buyer': claim.buyer.username,
                    'claimed_at': claim.claimed_at,
                }
                for claim in claims
            ],
            'charity_allocations': [
                {
                    'id': allocation.id,
                    'listing': allocation.listing.name,
                    'charity': allocation.charity.username,
                    'allocated_at': allocation.allocated_at,
                }
                for allocation in allocations
            ],
        })
