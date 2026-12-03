
from django.contrib import admin

from api.models import (
    SocialAccount,
    Company,
    Permission,
    Role,
    RolePermission,
    CompanyMembership,
    Customer,
    TicketCategory,
    Complaint,
    Ticket,
    TicketStatusHistory,
    ConversationMessage,
    MessageReadReceipt,
    ConversationAttachment,
    LiveChatSession,
    LiveChatMessage,
    LiveChatMessageReadReceipt,
    FAQCategory,
    FAQArticle,
    SLAPolicy,
    TicketSLA,
    Notification,
    TicketFeedback,
    AuditLog,
    CompanySetting,
)


@admin.register(SocialAccount)
class SocialAccountAdmin(admin.ModelAdmin):
    list_display = ("id", "provider", "email", "user", "created_at")
    search_fields = ("email", "provider", "user__username")


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug", "is_active", "created_at")
    search_fields = ("name", "slug")


@admin.register(ConversationMessage)
class ConversationMessageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "ticket",
        "sender",
        "is_internal",
        "read_at",
        "created_at",
    )
    list_filter = ("is_internal", "read_at")
    search_fields = ("message", "sender__username", "ticket__ticket_number")
    readonly_fields = ("created_at", "updated_at", "read_at")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "recipient",
        "is_read",
        "read_at",
        "created_at",
    )
    list_filter = ("is_read", "kind")
    search_fields = ("title", "body", "recipient__username")


admin.site.register([
    Permission,
    Role,
    RolePermission,
    CompanyMembership,
    Customer,
    TicketCategory,
    Complaint,
    Ticket,
    TicketStatusHistory,
    MessageReadReceipt,
    ConversationAttachment,
    LiveChatSession,
    LiveChatMessage,
    LiveChatMessageReadReceipt,
    FAQCategory,
    FAQArticle,
    SLAPolicy,
    TicketSLA,
    TicketFeedback,
    AuditLog,
    CompanySetting,
])
