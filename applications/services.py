
import requests
from django.conf import settings


def search_companies(company_name):

    url = "https://api.logo.dev/v2/search"

    headers = {
        "Authorization": f"Bearer {settings.LOGODEV_SECRET_KEY}"
    }

    params = {
        "q": company_name,
        "method": "match",
        "limit": 10
    }

    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=10
    )

    response.raise_for_status()

    return response.json().get("data", [])
