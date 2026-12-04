
from django.urls import path

from rest_framework_simplejwt.views import TokenRefreshView

from api.live_chat_views import (
    LiveChatSessionListView,
    LiveChatSessionAcceptView,
    LiveChatMessagesView,
    LiveChatSessionEndView,
)

from api.views import (
    AISupportView,
    GoogleLoginView,
    CompanyJoinView,
    RegisterView,
    CompanyRegisterView,
    LoginView,

    # Customer APIs
    CustomerComplaintCreateView,
    CustomerTicketListView,

    # Agent APIs
    AgentPendingComplaintsView,
    AgentAssignedTicketListView,
    AgentAcceptComplaintView,

    # Admin Agent APIs
    AdminAgentListView,
    AdminAgentDetailView,

    # Admin Customer APIs
    AdminCustomerListView,
    AdminCustomerDetailView,
    AdminCustomerHistoryView,

    # Admin Complaint and Ticket APIs
    AdminComplaintListView,
    AdminTicketListView,
    AdminTicketAssignmentView,
    AgentTicketStatusUpdateView,
    AdminTicketStatusUpdateView,
    TicketConversationView,
    TicketAttachmentDownloadView,
    TicketCategoryOptionsView,

    # Admin Ticket Category APIs
    AdminTicketCategoryListView,
    AdminTicketCategoryDetailView,

    # Advanced platform APIs
    FAQView,
        FAQCategoryView,
        BulkFAQView,
        SLAPolicyView,
        NotificationListView,
        TicketFeedbackView,
        CompanyReportsView,
        AuditLogView,
        CompanySettingsView,
)


urlpatterns = [
    path(
    "companies/<int:company_id>/ai-support/",
    AISupportView.as_view(),
    name="ai-support",
),
    # FAQ and Knowledge Base
    path('companies/<int:company_id>/faqs/', FAQView.as_view(), name='company-faqs'),
    path(
    'companies/<int:company_id>/faqs/bulk/',
    BulkFAQView.as_view(),
    name='bulk-faqs'
),
    path('companies/<int:company_id>/faq-categories/', FAQCategoryView.as_view(), name='faq-categories'),

    # SLA Policies
    path('companies/<int:company_id>/admin/sla-policies/', SLAPolicyView.as_view(), name='sla-policies'),

    # Notifications
    path('companies/<int:company_id>/notifications/', NotificationListView.as_view(), name='notifications'),


    # Feedback, reports, audit and company settings
    path('companies/<int:company_id>/tickets/<int:ticket_id>/feedback/', TicketFeedbackView.as_view(), name='ticket-feedback'),
    path('companies/<int:company_id>/admin/reports/', CompanyReportsView.as_view(), name='company-reports'),
    path('companies/<int:company_id>/admin/audit-logs/', AuditLogView.as_view(), name='audit-logs'),
    path('companies/<int:company_id>/admin/settings/', CompanySettingsView.as_view(), name='company-settings'),

    path('companies/<int:company_id>/ticket-categories/', TicketCategoryOptionsView.as_view(), name='ticket-category-options'),

    # Live customer support chat
    path(
        'companies/<int:company_id>/live-chat/',
        LiveChatSessionListView.as_view(),
        name='live-chat-sessions',
    ),
    path(
        'companies/<int:company_id>/live-chat/<int:session_id>/accept/',
        LiveChatSessionAcceptView.as_view(),
        name='live-chat-accept',
    ),
    path(
        'companies/<int:company_id>/live-chat/<int:session_id>/messages/',
        LiveChatMessagesView.as_view(),
        name='live-chat-messages',
    ),
    path(
        'companies/<int:company_id>/live-chat/<int:session_id>/end/',
        LiveChatSessionEndView.as_view(),
        name='live-chat-end',
    ),

    # Authentication APIs
    path('auth/google/', GoogleLoginView.as_view(), name='google-login'),
    path('auth/join-company/', CompanyJoinView.as_view(), name='company-join'),
    path('auth/company/register/', CompanyRegisterView.as_view(), name='company-register'),
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),

    # Customer APIs
    path(
        'companies/<int:company_id>/complaints/',
        CustomerComplaintCreateView.as_view(),
        name='customer-complaint-create'
    ),
    path(
        'companies/<int:company_id>/customer/tickets/',
        CustomerTicketListView.as_view(),
        name='customer-ticket-list'
    ),

    # Agent APIs
    path('companies/<int:company_id>/agent/tickets/', AgentAssignedTicketListView.as_view(), name='agent-ticket-list'),
    path(
        'companies/<int:company_id>/agent/complaints/',
        AgentPendingComplaintsView.as_view(),
        name='agent-pending-complaints'
    ),
    path(
        'companies/<int:company_id>/agent/complaints/accept/',
        AgentAcceptComplaintView.as_view(),
        name='agent-accept-complaint'
    ),

    # Admin Agent APIs
    path(
        'companies/<int:company_id>/admin/agents/',
        AdminAgentListView.as_view(),
        name='admin-agent-list'
    ),
    path(
        'companies/<int:company_id>/admin/agents/<int:agent_id>/',
        AdminAgentDetailView.as_view(),
        name='admin-agent-detail'
    ),

    # Admin Customer APIs
    path(
        'companies/<int:company_id>/admin/customers/',
        AdminCustomerListView.as_view(),
        name='admin-customer-list'
    ),
    path(
        'companies/<int:company_id>/admin/customers/<int:customer_id>/',
        AdminCustomerDetailView.as_view(),
        name='admin-customer-detail'
    ),
    path(
        'companies/<int:company_id>/admin/customers/<int:customer_id>/history/',
        AdminCustomerHistoryView.as_view(),
        name='admin-customer-history'
    ),

    # Admin Complaint API
    path(
        'companies/<int:company_id>/admin/complaints/',
        AdminComplaintListView.as_view(),
        name='admin-complaint-list'
    ),

    # Admin Ticket APIs
    path(
        'companies/<int:company_id>/admin/tickets/',
        AdminTicketListView.as_view(),
        name='admin-ticket-list'
    ),
    path(
        'companies/<int:company_id>/admin/tickets/<int:ticket_id>/assign/',
        AdminTicketAssignmentView.as_view(),
        name='admin-ticket-assign'
    ),

    # Ticket Conversations
    path(
        'companies/<int:company_id>/tickets/<int:ticket_id>/messages/',
        TicketConversationView.as_view(),
        name='ticket-conversation',
    ),
    path(
        'companies/<int:company_id>/tickets/<int:ticket_id>/attachments/<int:attachment_id>/',
        TicketAttachmentDownloadView.as_view(),
        name='ticket-attachment-download',
    ),

    # Ticket Status APIs
    path(
        'companies/<int:company_id>/agent/tickets/<int:ticket_id>/status/',
        AgentTicketStatusUpdateView.as_view(),
        name='agent-ticket-status-update'
    ),
    path(
        'companies/<int:company_id>/admin/tickets/<int:ticket_id>/status/',
        AdminTicketStatusUpdateView.as_view(),
        name='admin-ticket-status-update'
    ),

    # Admin Ticket Category APIs
    path(
        'companies/<int:company_id>/admin/categories/',
        AdminTicketCategoryListView.as_view(),
        name='admin-ticket-category-list'
    ),
    path(
        'companies/<int:company_id>/admin/categories/<int:category_id>/',
        AdminTicketCategoryDetailView.as_view(),
        name='admin-ticket-category-detail'
    ),
]
