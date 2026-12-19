
from django.urls import path

from .views import (
    FoodListingListCreateView,
    ClaimListingView,
    CharityListingView,
    CharityAllocationView,
    VendorMyListingsView,
    BuyerMyClaimsView,
)

urlpatterns = [
    path('', FoodListingListCreateView.as_view(), name='listing-list-create'),

    path(
        'my-listings/',
        VendorMyListingsView.as_view(),
        name='vendor-my-listings'
    ),

    path(
        '<int:listing_id>/claim/',
        ClaimListingView.as_view(),
        name='claim-listing'
    ),

    path('charity/', CharityListingView.as_view(), name='charity-listings'),

    path(
        'charity/<int:listing_id>/allocate/',
        CharityAllocationView.as_view(),
        name='charity-allocation'
    ),

    path(
    'my-claims/',
    BuyerMyClaimsView.as_view(),
    name='buyer-my-claims'
    ),

]
