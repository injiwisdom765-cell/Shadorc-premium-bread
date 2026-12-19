from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("shop", "0027_alter_branch_whatsapp_number_and_more"),
    ]

    operations = [
        migrations.RenameField(
            model_name="branch",
            old_name="staff_user",
            new_name="manager",
        ),
        migrations.AddField(
            model_name="branch",
            name="city",
            field=models.CharField(
                choices=[("jos", "Jos"), ("abuja", "Abuja")],
                default="jos",
                max_length=10,
            ),
        ),
    ]
