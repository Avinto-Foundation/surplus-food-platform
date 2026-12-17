
from django.urls import path

from .views import (
    FoodListingListCreateView,
    ClaimListingView,
    CharityListingView,
    CharityAllocationView,
)

urlpatterns = [
    path('', FoodListingListCreateView.as_view(), name='listing-list-create'),
    path('<int:listing_id>/claim/', ClaimListingView.as_view(), name='claim-listing'),
    path('charity/', CharityListingView.as_view(), name='charity-listings'),
    path(
        'charity/<int:listing_id>/allocate/',
        CharityAllocationView.as_view(),
        name='charity-allocation'
    ),
]
