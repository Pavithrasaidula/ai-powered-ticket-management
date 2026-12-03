# Restore live chat models with tenant-scoped access and read receipts.

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("api", "0017_message_read_receipts_and_sla_breaches"),
    ]

    operations = [
        migrations.CreateModel(
            name="LiveChatSession",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("waiting", "Waiting"), ("active", "Active"), ("ended", "Ended")], default="waiting", max_length=20)),
                ("subject", models.CharField(blank=True, max_length=200)),
                ("started_at", models.DateTimeField(auto_now_add=True)),
                ("ended_at", models.DateTimeField(blank=True, null=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("assigned_agent", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="assigned_live_chat_sessions", to=settings.AUTH_USER_MODEL)),
                ("company", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="live_chat_sessions", to="api.company")),
                ("customer", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="customer_live_chat_sessions", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "db_table": "live_chat_sessions",
                "ordering": ["-started_at"],
            },
        ),
        migrations.AddIndex(
            model_name="livechatsession",
            index=models.Index(fields=["company", "status", "started_at"], name="livechat_company_status_idx"),
        ),
        migrations.AddIndex(
            model_name="livechatsession",
            index=models.Index(fields=["customer", "status"], name="livechat_customer_status_idx"),
        ),
        migrations.CreateModel(
            name="LiveChatMessage",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("message", models.TextField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("sender", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="live_chat_messages", to=settings.AUTH_USER_MODEL)),
                ("session", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="messages", to="api.livechatsession")),
            ],
            options={
                "db_table": "live_chat_messages",
                "ordering": ["created_at", "id"],
            },
        ),
        migrations.AddIndex(
            model_name="livechatmessage",
            index=models.Index(fields=["session", "created_at"], name="lcmsg_sess_created_idx"),
        ),
        migrations.CreateModel(
            name="LiveChatMessageReadReceipt",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("read_at", models.DateTimeField(auto_now_add=True)),
                ("message", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="read_receipts", to="api.livechatmessage")),
                ("reader", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="live_chat_read_receipts", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "db_table": "live_chat_message_read_receipts",
            },
        ),
        migrations.AddConstraint(
            model_name="livechatmessagereadreceipt",
            constraint=models.UniqueConstraint(fields=("message", "reader"), name="unique_livechat_message_reader"),
        ),
        migrations.AddIndex(
            model_name="livechatmessagereadreceipt",
            index=models.Index(fields=["reader", "read_at"], name="livechat_read_reader_at_idx"),
        ),
    ]
