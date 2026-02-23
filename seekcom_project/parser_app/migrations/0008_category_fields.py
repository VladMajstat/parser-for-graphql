from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("parser_app", "0007_category"),
    ]

    operations = [
        migrations.AddField(
            model_name="category",
            name="classification_id",
            field=models.CharField(db_index=True, max_length=10, default=""),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="category",
            name="slug",
            field=models.CharField(db_index=True, max_length=255, default=""),
            preserve_default=False,
        ),
        migrations.RemoveField(
            model_name="category",
            name="is_active",
        ),
        migrations.RemoveField(
            model_name="category",
            name="created_at",
        ),
        migrations.RemoveField(
            model_name="category",
            name="updated_at",
        ),
    ]
