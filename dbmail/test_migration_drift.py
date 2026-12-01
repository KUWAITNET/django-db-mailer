# -*- coding: utf-8 -*-

import os
import subprocess
import sys
import tempfile
import textwrap

from django.test import SimpleTestCase

import dbmail

SETTINGS = '''
SECRET_KEY = 'drift'
USE_TZ = True
SITE_ID = 1
INSTALLED_APPS = [
    'django.contrib.auth', 'django.contrib.contenttypes',
    'django.contrib.sites', 'dbmail',
]
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3',
                         'NAME': ':memory:'}}
'''

CUSTOM_SETTINGS = SETTINGS + '''
from django.utils.translation import gettext_lazy as _

DB_MAILER_MODEL_HTMLFIELD = 'drift_fields.EditorField'
DB_MAILER_BACKEND = {
    'mail': 'example.backends.mail',
    'tts': 'example.backends.tts',
    'sms': 'example.backends.sms',
    'push': 'example.backends.push',
    'bot': 'example.backends.bot',
}
DB_MAILER_BACKENDS_MODEL_CHOICES = (
    ('example.backends.mail', _('Mail')),
    ('example.backends.sms', _('SMS')),
)
DB_MAILER_PRIORITY_STEPS = ((1, _('Urgent')), (5, _('Normal')))
DB_MAILER_DEFAULT_PRIORITY = 5
DB_MAILER_DEFAULT_CATEGORY = 1
DB_MAILER_DEFAULT_FROM_EMAIL = 1
'''

# An editor field like ckeditor's: a TextField with its own extra option.
EDITOR_FIELD = '''
from django.db import models


class EditorField(models.TextField):
    def __init__(self, *args, config_name='default', **kwargs):
        self.config_name = config_name
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        kwargs['config_name'] = self.config_name
        return name, path, args, kwargs
'''


class MigrationDriftTestCase(SimpleTestCase):
    """dbmail's migrations must match its models whatever DB_MAILER_*
    settings a project uses, so makemigrations never writes migrations
    into the installed dbmail package."""

    def run_django(self, settings_source, *args):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, 'drift_settings.py'), 'w') as f:
                f.write(textwrap.dedent(settings_source))
            with open(os.path.join(tmp, 'drift_fields.py'), 'w') as f:
                f.write(EDITOR_FIELD)
            package_root = os.path.dirname(os.path.dirname(dbmail.__file__))
            env = dict(
                os.environ,
                DJANGO_SETTINGS_MODULE='drift_settings',
                PYTHONPATH=os.pathsep.join(
                    [tmp, package_root] + [p for p in sys.path if p]),
            )
            return subprocess.run(
                [sys.executable] + list(args),
                env=env, cwd=tmp, capture_output=True, text=True)

    def makemigrations_check(self, settings_source):
        return self.run_django(
            settings_source, '-m', 'django', 'makemigrations', 'dbmail',
            '--check', '--dry-run')

    def assertNoChanges(self, result):
        self.assertEqual(
            result.returncode, 0,
            'dbmail has pending migrations:\n%s%s' % (
                result.stdout, result.stderr))
        self.assertIn('No changes detected', result.stdout)

    def test_default_settings(self):
        self.assertNoChanges(self.makemigrations_check(SETTINGS))

    def test_custom_settings(self):
        self.assertNoChanges(self.makemigrations_check(CUSTOM_SETTINGS))

    def test_custom_settings_apply_at_runtime(self):
        script = textwrap.dedent('''
            import django
            django.setup()
            from drift_fields import EditorField
            from dbmail.models import (
                MailBaseTemplate, MailLog, MailSubscription, MailTemplate)
            get = lambda model, name: model._meta.get_field(name)
            priority = get(MailTemplate, 'priority')
            assert [c[0] for c in priority.choices] == [1, 5], priority.choices
            assert priority.default == 5
            assert get(MailTemplate, 'category').default == 1
            assert get(MailTemplate, 'from_email').default == 1
            for model in (MailTemplate, MailBaseTemplate):
                assert isinstance(get(model, 'message'), EditorField)
                get(model, 'message').formfield()
            backend = get(MailLog, 'backend')
            assert ('mail', 'example.backends.mail') in backend.choices
            backend = get(MailSubscription, 'backend')
            assert backend.default == 'example.backends.mail'
            assert [c[0] for c in backend.choices] == [
                'example.backends.mail', 'example.backends.sms']
            print('runtime ok')
        ''')
        result = self.run_django(CUSTOM_SETTINGS, '-c', script)
        self.assertEqual(
            result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('runtime ok', result.stdout)
