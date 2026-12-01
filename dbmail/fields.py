# -*- encoding: utf-8 -*-

import inspect

from django.db import models

from dbmail import app_installed

HTMLField = models.TextField
DataTextField = models.TextField

if app_installed('tinymce'):
    try:
        from tinymce.models import HTMLField

    except ImportError:
        pass

if app_installed('ckeditor'):
    try:
        from ckeditor.fields import RichTextField as HTMLField

    except ImportError:
        pass


# Fields whose options come from DB_MAILER_* settings (choices, defaults, the
# HTML editor field class) must not leak those settings into migrations.
# Otherwise every project with custom settings sees pending dbmail migrations,
# and makemigrations writes them into the installed dbmail package. The helpers
# below keep the project's values at runtime but report dbmail's built-in
# values to the migration framework. None of these options change the
# database schema.

_FIELD_PATH_PREFIXES = (
    'django.db.models.fields.related',
    'django.db.models.fields.files',
    'django.db.models.fields.json',
    'django.db.models.fields.proxy',
    'django.db.models.fields',
)

_TEXT_FIELD_KWARGS = frozenset(
    name for name in inspect.signature(models.Field.__init__).parameters
    if name != 'self'
) | {'db_collation'}

_cache = {}


def _field_path(field_class):
    """Import path that Field.deconstruct() reports for field_class."""
    path = '%s.%s' % (field_class.__module__, field_class.__qualname__)
    for prefix in _FIELD_PATH_PREFIXES:
        if path.startswith(prefix + '.'):
            return 'django.db.models' + path[len(prefix):]
    return path


def migration_pinned(field_class, **migration_kwargs):
    """Subclass of field_class that records migration_kwargs in migrations.

    The field behaves exactly like field_class. Only deconstruct(), which
    the migration framework uses, reports migration_kwargs (dbmail's
    built-in choices/default) instead of the values the field was built
    with from project settings.
    """
    key = ('pinned', field_class, tuple(sorted(migration_kwargs)))
    base = _cache.get(key)
    if base is None:
        path = _field_path(field_class)

        class Pinned(field_class):
            _migration_kwargs = {}

            def deconstruct(self):
                name, _, args, kwargs = super().deconstruct()
                kwargs.update(self._migration_kwargs)
                # Let field_class normalise the pinned values (e.g. choices)
                # the same way it does for fields built from migrations.
                _, _, args, kwargs = field_class(*args, **kwargs).deconstruct()
                return name, path, args, kwargs

        Pinned.__name__ = Pinned.__qualname__ = field_class.__name__
        _cache[key] = base = Pinned

    def factory(*args, **kwargs):
        field = base(*args, **kwargs)
        field._migration_kwargs = dict(migration_kwargs)
        return field

    return factory


def migration_text_field(field_class):
    """Subclass of field_class that migrations record as models.TextField.

    DB_MAILER_MODEL_HTMLFIELD picks an editor field (ckeditor, tinymce, ...).
    These are text columns that only change the admin widget, so dbmail's
    migrations always record a plain TextField.
    """
    key = ('text', field_class)
    cls = _cache.get(key)
    if cls is None:
        class MigrationTextField(field_class):
            def deconstruct(self):
                name, _, args, kwargs = super().deconstruct()
                kwargs = {
                    k: v for k, v in kwargs.items() if k in _TEXT_FIELD_KWARGS}
                return name, 'django.db.models.TextField', [], kwargs

        MigrationTextField.__name__ = field_class.__name__
        MigrationTextField.__qualname__ = field_class.__qualname__
        _cache[key] = cls = MigrationTextField
    return cls
