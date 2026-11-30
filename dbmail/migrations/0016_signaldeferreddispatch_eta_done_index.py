# index_together was removed in Django 5.1. Keep the existing (eta, done)
# index and give it the explicit name that Meta.indexes now declares.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('dbmail', '0015_auto_20180926_1206'),
    ]

    operations = [
        migrations.RenameIndex(
            model_name='signaldeferreddispatch',
            new_name='dbmail_sdd_eta_done_idx',
            old_fields=('eta', 'done'),
        ),
    ]
