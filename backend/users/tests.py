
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
