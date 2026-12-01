"""Copy this file to local_settings.py and set values for your environment."""

# Generate a value with: python manage.py shell -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
SECRET_KEY = "replace-with-a-unique-secret-key"

# Never enable DEBUG in production.
DEBUG = True

# Add production domains here, for example: ["example.com", "www.example.com"]
ALLOWED_HOSTS = []

# Fill these in with your own database values. Do not commit local_settings.py.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "replace-with-database-name",
        "USER": "replace-with-database-user",
        "PASSWORD": "replace-with-database-password",
        "HOST": "localhost",
        "PORT": "5432",
    }
}
