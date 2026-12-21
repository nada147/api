"""Tests ciblés des commandes, exécutés séparément des anciens mocks globaux."""

from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from crapi.shop.models import Order, Product
from crapi.user.models import User, UserDetails


class OrderAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        now = timezone.now()
        cls.owner = User.objects.create(
            email="owner@example.test", password="!", created_on=now
        )
        cls.other_customer = User.objects.create(
            email="other@example.test", password="!", created_on=now
        )
        UserDetails.objects.create(user=cls.owner, name="Owner", available_credit=100)
        cls.product = Product.objects.create(
            name="Fixture product", price=10, image_url="https://example.test/image.png"
        )
        cls.order = Order.objects.create(
            user=cls.owner, product=cls.product, created_on=now
        )
        Order.objects.create(
            user=cls.other_customer, product=cls.product, created_on=now
        )

    def setUp(self):
        self.client = APIClient()
        self.orders_url = "/workshop/api/shop/orders"
        self.order_url = f"{self.orders_url}/{self.order.pk}"

        identity_patch = patch("utils.jwt.requests")
        self.identity = identity_patch.start()
        self.addCleanup(identity_patch.stop)
        self.identity.post.return_value.status_code = 200

        decode_patch = patch("utils.jwt.jwt.decode")
        self.decode = decode_patch.start()
        self.addCleanup(decode_patch.stop)

        payment_patch = patch("crapi.shop.views.requests")
        self.payment = payment_patch.start()
        self.addCleanup(payment_patch.stop)
        self.payment.post.return_value.status_code = 200
        self.payment.post.return_value.json.return_value = {"status": "fixture"}

    def authenticate(self, user):
        self.decode.return_value = {"sub": user.email}
        self.client.credentials(HTTP_AUTHORIZATION="Bearer fixture")

    def test_owner_can_read_order_with_payment(self):
        self.authenticate(self.owner)
        response = self.client.get(self.order_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["order"]["id"], self.order.pk)
        self.assertEqual(response.data["payment"], {"status": "fixture"})
        self.payment.post.assert_called_once()

    def test_missing_authentication_is_rejected(self):
        response = self.client.get(self.order_url)

        self.assertEqual(response.status_code, 401)
        self.identity.post.assert_not_called()
        self.payment.post.assert_not_called()

    def test_rejected_authentication_is_not_used(self):
        self.authenticate(self.owner)
        self.identity.post.return_value.status_code = 401
        response = self.client.get(self.order_url)

        self.assertEqual(response.status_code, 401)
        self.decode.assert_not_called()
        self.payment.post.assert_not_called()

    def test_order_outside_account_is_indistinguishable_from_missing_order(self):
        self.authenticate(self.other_customer)
        foreign = self.client.get(self.order_url)
        absent = self.client.get(f"{self.orders_url}/0")

        self.assertEqual(foreign.status_code, 404)
        self.assertEqual(absent.status_code, 404)
        self.assertEqual(foreign.data, absent.data)
        self.payment.post.assert_not_called()

    def test_detail_requires_order_id(self):
        self.authenticate(self.owner)
        response = self.client.get(self.orders_url)

        self.assertEqual(response.status_code, 404)
        self.payment.post.assert_not_called()

    def test_list_is_scoped_to_owner(self):
        self.authenticate(self.owner)
        response = self.client.get(f"{self.orders_url}/all")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [order["id"] for order in response.data["orders"]], [self.order.pk]
        )

    def test_owner_can_create_update_and_request_return(self):
        self.authenticate(self.owner)
        created = self.client.post(
            self.orders_url, {"product_id": self.product.pk, "quantity": 1}, format="json"
        )
        self.assertEqual(created.status_code, 200)
        order_id = created.data["id"]
        updated = self.client.put(
            f"{self.orders_url}/{order_id}", {"quantity": 2}, format="json"
        )
        self.assertEqual(updated.status_code, 200)
        returned = self.client.post(f"{self.orders_url}/return_order?order_id={order_id}")
        self.assertEqual(returned.status_code, 200)
        order = Order.objects.get(pk=order_id)
        self.assertEqual(order.user_id, self.owner.pk)
        self.assertEqual(order.quantity, 2)
        self.assertEqual(order.status, Order.STATUS_CHOICES.RETURN_PENDING.value)
