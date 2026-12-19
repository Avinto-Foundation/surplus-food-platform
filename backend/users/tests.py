from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User

from django.test import TestCase
from .serializers import RegisterSerializer


class RegisterSerializerTests(TestCase):

    def test_buyer_can_register(self):
        data = {
            'username': 'buyer_test',
            'email': 'buyer@example.com',
            'password': 'StrongPass123!',
            'role': 'BUYER',
        }

        serializer = RegisterSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_admin_cannot_register(self):
        data = {
            'username': 'admin_test',
            'email': 'admin@example.com',
            'password': 'StrongPass123!',
            'role': 'ADMIN',
        }

        serializer = RegisterSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('role', serializer.errors)

    def test_short_password_is_rejected(self):
        data = {
            'username': 'shortpass_test',
            'email': 'short@example.com',
            'password': 'Ab1!',
            'role': 'BUYER',
        }

        serializer = RegisterSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('password', serializer.errors)

    def test_common_password_is_rejected(self):
        data = {
            'username': 'weakpass_test',
            'email': 'weak@example.com',
            'password': 'password',
            'role': 'BUYER',
        }

        serializer = RegisterSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('password', serializer.errors)

class AdminOverviewAccessTests(APITestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin_test_user',
            email='admin_test@example.com',
            password='StrongPass123!',
            role='ADMIN'
        )

        self.vendor = User.objects.create_user(
            username='vendor_test_user',
            email='vendor_test@example.com',
            password='StrongPass123!',
            role='VENDOR'
        )

        self.url = '/api/auth/admin/overview/'

    def test_admin_can_access_overview(self):
        token = RefreshToken.for_user(self.admin).access_token
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {token}'
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_vendor_cannot_access_overview(self):
        token = RefreshToken.for_user(self.vendor).access_token
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {token}'
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_user_cannot_access_overview(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
