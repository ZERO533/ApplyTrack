from django.apps import AppConfig


class JobDiscoveryConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'job_discovery'

    def ready(self):
        import job_discovery.signals