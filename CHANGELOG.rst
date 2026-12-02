Changelog
=========

3.0.1 (unreleased)
------------------

Fixes
~~~~~

* Admin: the ``MailTemplate`` "Test template" and "Browse vars" buttons
  were missing on every supported Django version. Django placed
  ``dbmail.js`` before its ``jquery.init.js``, so the script stopped with
  ``TypeError: $ is not a function``.

  * The buttons are now rendered by the template
    ``dbmail/admin/change_form.html``. Only users with the
    ``dbmail.change_mailtemplate`` permission see them, as with the
    "Clean cache" link on the list page. These are the same users the
    views let in.
  * ``dbmail.js`` no longer needs jQuery to load. "Browse vars" uses a
    jQuery UI dialog when one is available (for example with Grappelli).
    Otherwise it uses a native ``<dialog>`` element, so it works in the
    plain Django admin. ``test_app_template()`` and ``show_apps_dialog()``
    are still available as ``window`` functions.
  * The "Browse vars" pages send ``X-Frame-Options: SAMEORIGIN``.
    ``XFrameOptionsMiddleware`` (default ``DENY``) used to block them in
    the dialog's ``<iframe>``.

3.0.0 (unreleased)
------------------

Security
~~~~~~~~

* Admin: being a staff user is no longer enough to read dbmail data.

  * ``MailLog`` (and its inline e-mail list) now requires the
    ``dbmail.view_maillog`` or ``dbmail.change_maillog`` permission.
    Before this, any staff user could list and open every mail log.
  * ``MailLogTrack`` now requires ``dbmail.view_maillogtrack`` or
    ``dbmail.change_maillogtrack``. Before this, any staff user could see
    tracking records (IP address, user agent, location).
  * The extra ``MailTemplate`` admin views (send test mail, clear cache,
    browse apps and model fields) now require the
    ``dbmail.change_mailtemplate`` permission.

  Log and tracking records stay read-only: POST is refused even for
  superusers.

Compatibility
~~~~~~~~~~~~~

* Supports Python 3.9 to 3.14 and Django 3.2 to 6.1. Python 2 and
  Django < 3.2 are no longer supported.
* Migration ``0016_signaldeferreddispatch_eta_done_index`` now also runs on
  Django < 4.1, where ``RenameIndex`` does not exist. It works on new
  databases and on databases created by 2.4.0. The resulting schema is the
  same on every Django version.
* New migration ``0017_alter_signaldeferreddispatch_done``. It records the
  ``NullBooleanField`` to ``BooleanField(null=True)`` change, which had no
  migration, and doesn't change the database.
* ``DBMailConfig.default_auto_field`` is set to ``AutoField``. This stops the
  ``models.W042`` warnings and stops Django 6.0+ from creating
  ``BigAutoField`` migrations for dbmail tables. ``default_app_config`` was
  removed.
* Removed or replaced APIs that newer Python and Django versions dropped:
  ``distutils`` (sending mail with model context failed on Python 3.12+),
  ``Options.module_name``, ``django.core.urlresolvers``,
  ``django.utils.importlib``, ``django.contrib.gis.geoip`` (mail open
  tracking failed when ``geoip2`` was not installed),
  ``ssl.wrap_socket`` (APNs provider), ``python_2_unicode_compatible``
  (kept in ``dbmail`` as a no-op), ``unicode()``, ``dict.iteritems()`` and
  invalid regex escape sequences.
* Fixed Python 3 bytes/str bugs in the pushall, centrifugo, twilio, iqsms,
  slack, prowl, pushover, boxcar and microsoft providers.

Migrations no longer depend on project settings
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

* Several model fields take their choices, default or field class from
  ``DB_MAILER_*`` settings (``DB_MAILER_BACKEND``,
  ``DB_MAILER_BACKENDS_MODEL_CHOICES``, ``DB_MAILER_PRIORITY_STEPS``,
  ``DB_MAILER_DEFAULT_PRIORITY``, ``DB_MAILER_DEFAULT_CATEGORY``,
  ``DB_MAILER_DEFAULT_FROM_EMAIL`` and ``DB_MAILER_MODEL_HTMLFIELD``).
  Projects that changed any of them always had pending dbmail migrations,
  and ``makemigrations`` wrote new migration files into the installed
  dbmail package. Those fields now report dbmail's built-in values to
  the migration framework; your settings still apply at runtime. None of
  these options affect the database schema.
* ``DB_MAILER_MODEL_SUBSCRIPTION_DATA_FIELD`` is unchanged, because it can
  change the column type of custom subscription models.

Upgrade notes
~~~~~~~~~~~~~

* If ``makemigrations`` ever generated a dbmail migration inside your
  installed package (a file in ``site-packages/dbmail/migrations/`` that
  is not part of the release), ``pip install --upgrade`` does not remove
  it. ``migrate`` then fails with "Conflicting migrations detected". Delete
  such files, or install into a fresh environment, before running
  ``migrate``. Rows for them in the ``django_migrations`` table are
  harmless.

Tests
~~~~~

* Added admin permission tests and tests that send mail and track reads.
