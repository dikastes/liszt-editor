from django.apps import AppConfig


class DmontConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'dmont'
    verbose_name = 'DMOnt'

    def ready(self):
        super().ready()
        from dmont import reverse_links
        reverse_links.register_all()
