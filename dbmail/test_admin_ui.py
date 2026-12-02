# -*- coding: utf-8 -*-

import re
from urllib.parse import urljoin

from django.contrib.auth.models import Permission, User
from django.test import TestCase
from django.urls import reverse

from dbmail.models import MailTemplate


class MailTemplateAdminUITestCase(TestCase):
    """The MailTemplate admin pages render the "Test template", "Browse
    vars" and "Clean cache" tools only for users allowed to use them, and
    the links point at the right views."""

    @classmethod
    def setUpTestData(cls):
        cls.template = MailTemplate.objects.create(
            name='UI template', subject='Subject', message='Hello',
            slug='ui-template', is_html=False)

    def login_staff(self, *codenames):
        user = User.objects.create_user(
            'staff', password='secret', is_staff=True)
        user.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='dbmail', codename__in=codenames))
        self.client.force_login(user)

    def change_url(self):
        return reverse(
            'admin:dbmail_mailtemplate_change', args=(self.template.pk,))

    def get(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def link_href(self, html, css_class):
        match = re.search(
            r'<a href="([^"]+)" class="[^"]*\b%s\b' % css_class, html)
        return match and match.group(1)

    def test_change_page_tools_with_change_permission(self):
        self.login_staff('view_mailtemplate', 'change_mailtemplate')
        url = self.change_url()
        html = self.get(url)
        pk = self.template.pk
        self.assertEqual(
            urljoin(url, self.link_href(html, 'dbmail-test-template')),
            reverse('admin:send_mail_view', args=(pk,)))
        self.assertEqual(
            urljoin(url, self.link_href(html, 'dbmail-browse-vars')),
            reverse('admin:send_mail_apps_view', args=(pk,)))
        self.assertIn('dbmail/admin/js/dbmail.js', html)

    def test_change_page_tools_hidden_with_view_permission(self):
        self.login_staff('view_mailtemplate')
        html = self.get(self.change_url())
        self.assertIsNone(self.link_href(html, 'dbmail-test-template'))
        self.assertIsNone(self.link_href(html, 'dbmail-browse-vars'))

    def test_add_page_has_no_tools(self):
        self.login_staff('add_mailtemplate', 'change_mailtemplate')
        html = self.get(reverse('admin:dbmail_mailtemplate_add'))
        self.assertIsNone(self.link_href(html, 'dbmail-test-template'))

    def test_changelist_clean_cache_link(self):
        changelist = reverse('admin:dbmail_mailtemplate_changelist')
        self.login_staff('view_mailtemplate')
        self.assertNotIn('reset/cache/', self.get(changelist))
        User.objects.get(username='staff').user_permissions.add(
            Permission.objects.get(content_type__app_label='dbmail',
                                   codename='change_mailtemplate'))
        html = self.get(changelist)
        self.assertIn('href="./reset/cache/"', html)
        self.assertEqual(
            urljoin(changelist, './reset/cache/'),
            reverse('admin:clean_cache_view'))

    def test_browse_views_can_be_framed_by_the_admin(self):
        # "Browse vars" shows these pages in an <iframe>, which
        # XFrameOptionsMiddleware's default (DENY) would block.
        self.login_staff('change_mailtemplate')
        pk = self.template.pk
        for url in (
                reverse('admin:send_mail_apps_view', args=(pk,)),
                reverse('admin:browse_model_fields_view',
                        args=(pk, 'dbmail', 'mailtemplate'))):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['X-Frame-Options'], 'SAMEORIGIN')
