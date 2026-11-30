# -*- coding: utf-8 -*-

from django.contrib.auth.models import Permission, User
from django.test import TestCase
from django.urls import reverse

from dbmail.models import MailLog, MailLogEmail, MailLogTrack, MailTemplate


class AdminPermissionTestCase(TestCase):
    """Staff users must hold the model permission to reach dbmail admin
    pages; being staff alone is not enough."""

    @classmethod
    def setUpTestData(cls):
        cls.template = MailTemplate.objects.create(
            name='Permission template', subject='Subject',
            message='Hello {{ name }}', slug='permission-template',
            is_html=False,
        )
        cls.log = MailLog.objects.create(
            template=cls.template, log_id='permission-log')
        MailLogEmail.objects.create(
            log=cls.log, email='to@local.host', mail_type='to')
        # bulk_create skips MailLogTrack.save(), which does GeoIP lookups.
        MailLogTrack.objects.bulk_create([
            MailLogTrack(mail_log=cls.log, ip='127.0.0.1', is_read=True)])
        cls.track = MailLogTrack.objects.get(mail_log=cls.log)

    def login_staff(self, *perms):
        user = User.objects.create_user(
            'staff', password='secret', is_staff=True)
        for perm in perms:
            app_label, codename = perm.split('.')
            user.user_permissions.add(Permission.objects.get(
                content_type__app_label=app_label, codename=codename))
        self.client.force_login(user)
        return user

    def assertStatus(self, url, status, method='get'):
        response = getattr(self.client, method)(url)
        self.assertEqual(
            response.status_code, status,
            '%s %s returned %s, expected %s' % (
                method.upper(), url, response.status_code, status))

    # MailLog #################################################################
    def maillog_urls(self):
        return (
            reverse('admin:dbmail_maillog_changelist'),
            reverse('admin:dbmail_maillog_change', args=(self.log.pk,)),
        )

    def test_maillog_staff_without_permission_denied(self):
        self.login_staff()
        for url in self.maillog_urls():
            self.assertStatus(url, 403)

    def test_maillog_view_permission_allows_get(self):
        self.login_staff('dbmail.view_maillog')
        for url in self.maillog_urls():
            self.assertStatus(url, 200)

    def test_maillog_change_permission_allows_get_only(self):
        self.login_staff('dbmail.change_maillog')
        changelist, change = self.maillog_urls()
        self.assertStatus(changelist, 200)
        self.assertStatus(change, 200)
        self.assertStatus(change, 403, method='post')

    def test_maillog_post_denied_even_for_superuser(self):
        user = self.login_staff()
        user.is_superuser = True
        user.save()
        changelist, change = self.maillog_urls()
        self.assertStatus(change, 200)
        self.assertStatus(change, 403, method='post')

    # MailLogTrack ############################################################
    def maillogtrack_urls(self):
        return (
            reverse('admin:dbmail_maillogtrack_changelist'),
            reverse('admin:dbmail_maillogtrack_change', args=(self.track.pk,)),
        )

    def test_maillogtrack_staff_without_permission_denied(self):
        self.login_staff()
        for url in self.maillogtrack_urls():
            self.assertStatus(url, 403)

    def test_maillogtrack_view_permission_allows_get(self):
        self.login_staff('dbmail.view_maillogtrack')
        for url in self.maillogtrack_urls():
            self.assertStatus(url, 200)

    def test_maillogtrack_change_permission_allows_get_only(self):
        self.login_staff('dbmail.change_maillogtrack')
        changelist, change = self.maillogtrack_urls()
        self.assertStatus(changelist, 200)
        self.assertStatus(change, 200)
        self.assertStatus(change, 403, method='post')

    def test_maillog_permission_does_not_grant_maillogtrack(self):
        self.login_staff('dbmail.change_maillog')
        for url in self.maillogtrack_urls():
            self.assertStatus(url, 403)

    # MailTemplate extra admin views ##########################################
    def mailtemplate_extra_urls(self):
        pk = self.template.pk
        return (
            reverse('admin:send_mail_view', args=(pk,)),
            reverse('admin:send_mail_apps_view', args=(pk,)),
            reverse('admin:browse_model_fields_view',
                    args=(pk, 'dbmail', 'mailtemplate')),
            reverse('admin:clean_cache_view'),
        )

    def test_mailtemplate_extra_views_staff_without_permission_denied(self):
        self.login_staff()
        for url in self.mailtemplate_extra_urls():
            self.assertStatus(url, 403)

    def test_mailtemplate_extra_views_view_permission_denied(self):
        self.login_staff('dbmail.view_mailtemplate')
        for url in self.mailtemplate_extra_urls():
            self.assertStatus(url, 403)

    def test_mailtemplate_extra_views_change_permission_allowed(self):
        # The staff user has no email address, so send_mail_view only shows
        # an error message and redirects; nothing is sent.
        self.login_staff('dbmail.change_mailtemplate')
        send_mail, apps, browse, clean_cache = self.mailtemplate_extra_urls()
        self.assertStatus(send_mail, 302)
        self.assertStatus(apps, 200)
        self.assertStatus(browse, 200)
        self.assertStatus(clean_cache, 302)
