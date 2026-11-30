Changelog
=========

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

Tests
~~~~~

* Added admin permission tests and tests that send mail and track reads.
