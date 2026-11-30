# index_together was removed in Django 5.1. Keep the existing (eta, done)
# index and give it the explicit name that Meta.indexes now declares.
#
# migrations.RenameIndex only exists from Django 4.1. On older versions
# (Django 3.2 is still supported) the same change is done by
# RenameIndexTogether below: the unnamed index_together index is found by its
# columns, dropped, and created again under the new name. Both paths leave the
# same migration state and the same database schema.

import django
from django.db import migrations, models
from django.db.migrations.operations.base import Operation

MODEL_NAME = 'signaldeferreddispatch'
INDEX_NAME = 'dbmail_sdd_eta_done_idx'
OLD_FIELDS = ('eta', 'done')


class RenameIndexTogether(Operation):
    """Fallback for RenameIndex(old_fields=...) on Django < 4.1."""

    reversible = True
    reduces_to_sql = False

    def __init__(self, model_name, new_name, old_fields):
        self.model_name = model_name
        self.new_name = new_name
        self.old_fields = tuple(old_fields)

    def deconstruct(self):
        return (
            self.__class__.__name__, [], {
                'model_name': self.model_name,
                'new_name': self.new_name,
                'old_fields': self.old_fields,
            })

    @property
    def index(self):
        return models.Index(fields=list(self.old_fields), name=self.new_name)

    def state_forwards(self, app_label, state):
        model_state = state.models[app_label, self.model_name]
        model_state.options['index_together'] = {
            tuple(fields)
            for fields in model_state.options.get('index_together', ())
            if tuple(fields) != self.old_fields
        }
        model_state.options['indexes'] = [
            *model_state.options.get('indexes', []), self.index]
        state.reload_model(app_label, self.model_name, delay=True)

    def _index_names(self, schema_editor, model):
        columns = [model._meta.get_field(f).column for f in self.old_fields]
        connection = schema_editor.connection
        with connection.cursor() as cursor:
            constraints = connection.introspection.get_constraints(
                cursor, model._meta.db_table)
        return [
            name for name, info in constraints.items()
            if info['columns'] == columns and info['index']
            and not info['unique'] and not info['primary_key']
        ]

    def database_forwards(self, app_label, schema_editor, from_state,
                          to_state):
        model = to_state.apps.get_model(app_label, self.model_name)
        if not self.allow_migrate_model(schema_editor.connection.alias, model):
            return
        names = self._index_names(schema_editor, model)
        if self.new_name in names:
            return
        for name in names:
            schema_editor.execute(schema_editor._delete_index_sql(model, name))
        schema_editor.add_index(model, self.index)

    def database_backwards(self, app_label, schema_editor, from_state,
                           to_state):
        model = to_state.apps.get_model(app_label, self.model_name)
        if not self.allow_migrate_model(schema_editor.connection.alias, model):
            return
        schema_editor.remove_index(model, self.index)
        schema_editor.alter_index_together(model, set(), {self.old_fields})

    def describe(self):
        return 'Rename unnamed index for %s on %s to %s' % (
            ', '.join(self.old_fields), self.model_name, self.new_name)

    @property
    def migration_name_fragment(self):
        return 'rename_%s_%s' % (self.model_name, self.new_name.lower())


if django.VERSION >= (4, 1):
    RenameIndex = migrations.RenameIndex
else:
    RenameIndex = RenameIndexTogether


class Migration(migrations.Migration):

    dependencies = [
        ('dbmail', '0015_auto_20180926_1206'),
    ]

    operations = [
        RenameIndex(
            model_name=MODEL_NAME,
            new_name=INDEX_NAME,
            old_fields=OLD_FIELDS,
        ),
    ]
