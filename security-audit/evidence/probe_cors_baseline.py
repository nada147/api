import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "crapi_site.settings")
sys.path.insert(0, os.getcwd())

import django

django.setup()

from django.test import Client

response = Client().get(
    "/__baseline_cors_probe__",
    HTTP_ORIGIN="https://untrusted.invalid",
)

print(
    "status={0} allow_origin={1}".format(
        response.status_code,
        response.get("Access-Control-Allow-Origin"),
    )
)
