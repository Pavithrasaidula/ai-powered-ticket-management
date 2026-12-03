# Generated for recipient-specific read receipts and SLA breach tracking.

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("api", "0016_ticket_priority"),
    ]

    operations = [
        migrations.CreateModel(
            name="MessageReadReceipt",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("read_at", models.DateTimeField(auto_now_add=True)),
                ("message", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="read_receipts", to="api.conversationmessage")),
                ("reader", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="message_read_receipts", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "db_table": "message_read_receipts",
            },
        ),
        migrations.AddConstraint(
            model_name="messagereadreceipt",
            constraint=models.UniqueConstraint(fields=("message", "reader"), name="unique_message_read_receipt"),
        ),
        migrations.AddIndex(
            model_name="messagereadreceipt",
            index=models.Index(fields=["reader", "read_at"], name="message_rea_reader__f3a8d4_idx"),
        ),
        migrations.AddField(
            model_name="ticketsla",
            name="first_response_breached_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="ticketsla",
            name="resolution_breached_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
