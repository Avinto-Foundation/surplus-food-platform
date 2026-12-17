
from decimal import Decimal

from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

from .models import FoodListing


class FoodListingSerializer(serializers.ModelSerializer):
    current_price = serializers.SerializerMethodField()

    class Meta:
        model = FoodListing
        fields = [
            'id',
            'vendor',
            'name',
            'description',
            'quantity',
            'original_price',
            'current_price',
            'expiry_date',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'vendor',
            'current_price',
            'created_at',
        ]

    @extend_schema_field(
        serializers.DecimalField(max_digits=10, decimal_places=2)
    )
    def get_current_price(self, obj) -> Decimal:
        return obj.calculate_current_price()

    def create(self, validated_data):
        validated_data['current_price'] = validated_data['original_price']
        return super().create(validated_data)
