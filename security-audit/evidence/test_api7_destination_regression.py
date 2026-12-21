from unittest.mock import Mock, patch

from crapi.merchant.tests import MerchantTestCase


class API7DestinationRegressionTest(MerchantTestCase):
    def _invoke_callback(self, destination):
        response = Mock(status_code=200)
        response.json.return_value = {"sent": True}

        with patch("crapi.merchant.views.requests.get", return_value=response) as mock_get:
            self.contact_mechanic_request_body["mechanic_api"] = destination
            result = self.client.post(
                "/workshop/api/merchant/contact_mechanic",
                self.contact_mechanic_request_body,
                **self.user_auth_headers,
                content_type="application/json",
            )

        self.assertEqual(result.status_code, 200)
        return mock_get

    @patch("crapi.merchant.views.requests.get")
    def test_client_cannot_choose_callback_destination(self, mock_get):
        response = Mock(status_code=200)
        response.json.return_value = {"sent": True}
        mock_get.return_value = response
        supplied_destination = "https://callback.invalid/fixture"

        self.client.post(
            "/workshop/api/merchant/contact_mechanic",
            dict(self.contact_mechanic_request_body, mechanic_api=supplied_destination),
            **self.user_auth_headers,
            content_type="application/json",
        )
        self.assertNotEqual(mock_get.call_args.args[0], supplied_destination)

    def test_callback_requires_certificate_verification(self):
        mock_get = self._invoke_callback("https://callback.invalid/fixture")
        self.assertTrue(mock_get.call_args.kwargs.get("verify"))
