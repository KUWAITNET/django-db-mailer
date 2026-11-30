# -*- coding: utf-8 -*-

from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from dbmail import defaults, send_db_mail
from dbmail.models import (
    MailFromEmail, MailFromEmailCredential, MailLog, MailLogTrack,
    MailTemplate,
)


@mock.patch.object(defaults, 'ENABLE_CELERY', False)
class SendingTestCase(TestCase):
    """Send mail through the real backend code path (no celery)."""

    def setUp(self):
        MailTemplate.clean_cache()
        self.user = User.objects.create_user(
            'alice', email='alice@local.host', password='secret')

    def create_template(self, **kwargs):
        options = dict(
            name='Welcome', subject='Hi {{ username }}',
            message='<p>Hello {{ username }}</p>', slug='welcome',
            is_html=True, num_of_retries=1,
        )
        options.update(kwargs)
        return MailTemplate.objects.create(**options)

    def test_send_html_with_model_context(self):
        self.create_template()
        send_db_mail('welcome', 'to@local.host', self.user, use_celery=False)

        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.subject, 'Hi alice')
        self.assertEqual(message.to, ['to@local.host'])
        html = message.alternatives[0][0]
        self.assertIn('Hello alice', html)
        self.assertIn(reverse('db-mail-tracker', args=['x'])[:-3], html)

        log = MailLog.objects.get()
        self.assertTrue(log.is_sent)
        self.assertEqual(
            list(log.maillogemail_set.values_list('email', flat=True)),
            ['to@local.host'])

    def test_send_plain_with_dict_context(self):
        self.create_template(is_html=False, message='Hello {{ name }}')
        send_db_mail(
            'welcome', 'to@local.host', {'name': 'Bob'}, use_celery=False)
        self.assertEqual(mail.outbox[0].body, 'Hello Bob')

    def test_send_with_template_credentials(self):
        credential = MailFromEmailCredential.objects.create(
            host='smtp.local.host', port=25, username='user',
            password='pass', use_tls=False, fail_silently=False)
        from_email = MailFromEmail.objects.create(
            name='Robot', email='robot@local.host', credential=credential)
        self.create_template(from_email=from_email)

        send_db_mail('welcome', 'to@local.host', self.user, use_celery=False)

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].from_email, 'Robot <robot@local.host>')

    def test_read_tracker_creates_track(self):
        self.create_template()
        send_db_mail('welcome', 'to@local.host', self.user, use_celery=False)
        html = mail.outbox[0].alternatives[0][0]
        tracker_url = html.split('src="')[1].split('"')[0]
        path = tracker_url.split('example.com', 1)[1]

        response = self.client.get(
            path, HTTP_USER_AGENT='Mozilla/5.0', REMOTE_ADDR='10.0.0.1')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/gif')

        track = MailLogTrack.objects.get()
        self.assertEqual(track.mail_log, MailLog.objects.get())
        self.assertEqual(track.ip, '10.0.0.1')
        self.assertEqual(track.counter, 1)

        self.client.get(path, REMOTE_ADDR='10.0.0.1')
        track.refresh_from_db()
        self.assertEqual(track.counter, 2)
