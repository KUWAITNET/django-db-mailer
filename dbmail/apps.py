# -*- encoding: utf-8 -*-

from django.utils.translation import gettext_lazy as _
from django.apps import AppConfig


class DBMailConfig(AppConfig):
    name = 'dbmail'
    # Keep the integer primary keys of the existing migrations. Without this
    # Django 3.2-5.2 warn (models.W042) and Django 6.0+ (BigAutoField
    # default) would want a migration for every dbmail table.
    default_auto_field = 'django.db.models.AutoField'
    verbose_name = _('DB Mailer')

    def ready(self):
        from dbmail import initial_signals
        from dbmail.defaults import ALLOWED_MODELS_ON_ADMIN

        if 'Signal' in ALLOWED_MODELS_ON_ADMIN:
            initial_signals()
