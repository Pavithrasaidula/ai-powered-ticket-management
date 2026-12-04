
from django.contrib.auth import get_user_model
from django.test import TestCase, RequestFactory
from types import SimpleNamespace
from datetime import timedelta
from unittest.mock import patch

from django.core.management import call_command
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from api.models import CompanyMembership, Role
from api.permissions import HasCompanyPermission, IsCompanyAdmin, IsCompanyMember
from api.services.authorization_service import (
    assign_company_role,
    create_company_with_admin,
)

User = get_user_model()


class CompanyAuthorizationTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.admin = User.objects.create_user(
            username="admin", password="test-pass-123"
        )
        self.agent = User.objects.create_user(
            username="agent", password="test-pass-123"
        )
        self.other = User.objects.create_user(
            username="other", password="test-pass-123"
        )
        self.company = create_company_with_admin(
            name="Acme Support",
            slug="acme-support",
            admin_user=self.admin
        )
        self.agent_role = Role.objects.get(
            company=self.company, slug="agent"
        )
        CompanyMembership.objects.create(
            user=self.agent,
            company=self.company,
            role=self.agent_role
        )

    def _request(self, user):
        request = self.factory.get("/")
        request.user = user
        return request

    def _view(self, company_id, required_permission=None):
        return SimpleNamespace(
            kwargs={"company_id": company_id},
            required_permission=required_permission,
        )

    def test_company_creation_creates_roles_and_admin_membership(self):
        membership = CompanyMembership.objects.get(
            user=self.admin, company=self.company
        )
        self.assertEqual(membership.role.slug, "company_admin")
        self.assertEqual(
            set(
                Role.objects.filter(company=self.company).values_list(
                    "slug", flat=True
                )
            ),
            {"company_admin", "manager", "agent", "customer"},
        )

    def test_active_member_is_allowed(self):
        self.assertTrue(
            IsCompanyMember().has_permission(
                self._request(self.agent),
                self._view(self.company.id)
            )
        )

    def test_non_member_is_denied(self):
        self.assertFalse(
            IsCompanyMember().has_permission(
                self._request(self.other),
                self._view(self.company.id)
            )
        )

    def test_permission_code_is_enforced(self):
        self.assertTrue(
            HasCompanyPermission().has_permission(
                self._request(self.agent),
                self._view(self.company.id, "tickets.create")
            )
        )
        self.assertFalse(
            HasCompanyPermission().has_permission(
                self._request(self.agent),
                self._view(self.company.id, "members.manage")
            )
        )

    def test_company_admin_check(self):
        self.assertTrue(
            IsCompanyAdmin().has_permission(
                self._request(self.admin),
                self._view(self.company.id)
            )
        )
        self.assertFalse(
            IsCompanyAdmin().has_permission(
                self._request(self.agent),
                self._view(self.company.id)
            )
        )

    def test_member_assignment_requires_management_permission(self):
        new_user = User.objects.create_user(
            username="new-agent",
            password="test-pass-123"
        )
        with self.assertRaises(Exception):
            assign_company_role(
                actor=self.agent,
                user=new_user,
                company_id=self.company.id,
                role_id=self.agent_role.id,
            )

        membership, created = assign_company_role(
            actor=self.admin,
            user=new_user,
            company_id=self.company.id,
            role_id=self.agent_role.id,
        )
        self.assertTrue(created)
        self.assertEqual(membership.role_id, self.agent_role.id)

    def test_role_from_another_company_cannot_be_assigned(self):
        another_company = create_company_with_admin(
            name="Other Co",
            slug="other-co",
            admin_user=self.other
        )
        other_role = Role.objects.get(
            company=another_company,
            slug="agent"
        )
        with self.assertRaises(Exception):
            assign_company_role(
                actor=self.admin,
                user=self.other,
                company_id=self.company.id,
                role_id=other_role.id,
            )


from rest_framework.test import APIClient
from api.models import (
    FAQCategory,
    FAQArticle,
    SLAPolicy,
    Notification,
    CompanySetting,
)


class CompanyOnboardingAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_company_registration_creates_admin_and_default_roles(self):
        response = self.client.post(
            "/api/auth/company/register/",
            {
                "company_name": "Onboarding Test Co",
                "username": "onboarding-admin",
                "email": "onboarding-admin@example.test",
                "password": "Strong-test-pass-123",
                "confirm_password": "Strong-test-pass-123",
                "first_name": "Onboarding",
                "last_name": "Admin",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        company_id = response.data["company"]["id"]

        membership = CompanyMembership.objects.get(
            user__username="onboarding-admin",
            company_id=company_id
        )
        self.assertEqual(membership.role.slug, "company_admin")
        self.assertEqual(
            set(
                Role.objects.filter(company_id=company_id).values_list(
                    "slug", flat=True
                )
            ),
            {"company_admin", "manager", "agent", "customer"},
        )

    def test_customer_registration_joins_selected_company(self):
        admin = User.objects.create_user(
            username="tenant-admin",
            email="tenant-admin@example.test",
            password="Strong-test-pass-123",
        )
        company = create_company_with_admin(
            name="Customer Signup Co",
            slug="customer-signup-co",
            admin_user=admin
        )
        response = self.client.post(
            "/api/auth/register/",
            {
                "company_id": company.id,
                "username": "tenant-customer",
                "email": "tenant-customer@example.test",
                "password": "Strong-test-pass-123",
                "confirm_password": "Strong-test-pass-123",
                "first_name": "Tenant",
                "last_name": "Customer",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)

        membership = CompanyMembership.objects.get(
            user__username="tenant-customer",
            company=company
        )
        self.assertEqual(membership.role.slug, "customer")

    def test_authenticated_user_can_join_company_as_customer(self):
        admin = User.objects.create_user(
            username="join-admin",
            email="join-admin@example.test",
            password="Strong-test-pass-123",
        )
        company = create_company_with_admin(
            name="Joinable Company",
            slug="joinable-company",
            admin_user=admin,
        )
        user = User.objects.create_user(
            username="joining-customer",
            email="joining-customer@example.test",
            password="Strong-test-pass-123",
        )
        self.client.force_authenticate(user=user)

        response = self.client.post(
            "/api/auth/join-company/",
            {"company_id": company.id},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        membership = CompanyMembership.objects.get(
            user=user,
            company=company,
        )
        self.assertEqual(membership.role.slug, "customer")
        self.assertTrue(
            Customer.objects.filter(
                company=company,
                email=user.email,
            ).exists()
        )

        repeated = self.client.post(
            "/api/auth/join-company/",
            {"company_id": company.id},
            format="json",
        )
        self.assertEqual(repeated.status_code, 200)

    def test_customer_registration_rejects_weak_password(self):
        admin = User.objects.create_user(
            username="weak-password-admin",
            email="weak-password-admin@example.test",
            password="Strong-test-pass-123",
        )
        company = create_company_with_admin(
            name="Password Policy Company",
            slug="password-policy-company",
            admin_user=admin,
        )
        response = self.client.post(
            "/api/auth/register/",
            {
                "company_id": company.id,
                "username": "weak-password-user",
                "email": "weak-password-user@example.test",
                "password": "password",
                "confirm_password": "password",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)

    def test_company_join_does_not_downgrade_existing_agent(self):
        admin = User.objects.create_user(
            username="role-admin",
            email="role-admin@example.test",
            password="Strong-test-pass-123",
        )
        company = create_company_with_admin(
            name="Role Protected Company",
            slug="role-protected-company",
            admin_user=admin,
        )
        agent = User.objects.create_user(
            username="existing-agent",
            email="existing-agent@example.test",
            password="Strong-test-pass-123",
        )
        agent_role = Role.objects.get(company=company, slug="agent")
        CompanyMembership.objects.create(
            user=agent,
            company=company,
            role=agent_role,
        )
        self.client.force_authenticate(user=agent)

        response = self.client.post(
            "/api/auth/join-company/",
            {"company_id": company.id},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            CompanyMembership.objects.get(
                user=agent,
                company=company,
            ).role.slug,
            "agent",
        )

    def test_refresh_token_rotation_blacklists_the_previous_token(self):
        user = User.objects.create_user(
            username="refresh-user",
            email="refresh-user@example.test",
            password="Strong-test-pass-123",
        )
        old_refresh = str(RefreshToken.for_user(user))

        rotated = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": old_refresh},
            format="json",
        )
        self.assertEqual(rotated.status_code, 200)
        self.assertIn("refresh", rotated.data)

        reused = self.client.post(
            "/api/auth/token/refresh/",
            {"refresh": old_refresh},
            format="json",
        )
        self.assertEqual(reused.status_code, 401)

    def test_inactive_user_cannot_log_in(self):
        user = User.objects.create_user(
            username="inactive-user",
            email="inactive-user@example.test",
            password="Strong-test-pass-123",
            is_active=False,
        )
        response = self.client.post(
            "/api/auth/login/",
            {
                "email": user.email,
                "password": "Strong-test-pass-123",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 401)

    @patch("api.views.authenticate_google_user")
    def test_google_login_can_join_selected_company(self, authenticate):
        admin = User.objects.create_user(
            username="google-company-admin",
            email="google-company-admin@example.test",
            password="Strong-test-pass-123",
        )
        company = create_company_with_admin(
            name="Google Join Company",
            slug="google-join-company",
            admin_user=admin,
        )
        google_user = User.objects.create_user(
            username="google-customer",
            email="google-customer@example.test",
        )
        authenticate.return_value = (google_user, True)

        response = self.client.post(
            "/api/auth/google/",
            {
                "id_token": "test-google-id-token",
                "company_id": company.id,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["requires_company_selection"])
        self.assertEqual(
            response.data["selected_company"]["id"],
            company.id,
        )
        self.assertEqual(
            CompanyMembership.objects.get(
                user=google_user,
                company=company,
            ).role.slug,
            "customer",
        )

    def test_company_registration_rejects_duplicate_slug(self):
        admin = User.objects.create_user(
            username="existing-admin",
            email="existing-admin@example.test",
            password="Strong-test-pass-123",
        )
        create_company_with_admin(
            name="Existing Company",
            slug="existing-company",
            admin_user=admin
        )
        response = self.client.post(
            "/api/auth/company/register/",
            {
                "company_name": "Existing Company",
                "username": "another-admin",
                "email": "another-admin@example.test",
                "password": "Strong-test-pass-123",
                "confirm_password": "Strong-test-pass-123",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 409)


class SupportPlatformAPITests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="support-admin",
            email="support-admin@example.test",
            password="Strong-test-pass-123"
        )
        self.company = create_company_with_admin(
            name="Support Test Co",
            slug="support-test-co",
            admin_user=self.admin
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)
        self.base = f"/api/companies/{self.company.id}/"

    def test_faq_category_and_article_flow(self):
        response = self.client.post(
            self.base + "faq-categories/",
            {"name": "Accounts", "description": "Account help"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        category_id = response.data["id"]

        response = self.client.post(
            self.base + "faqs/",
            {
                "category": category_id,
                "question": "How do I reset my password?",
                "answer": "Use the password reset page.",
                "is_published": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)

        response = self.client.get(self.base + "faqs/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    @patch("api.views.generate_ai_response")
    def test_ai_support_uses_company_faq_and_does_not_create_ticket(self, generate):
        customer_user = User.objects.create_user(
            username="ai-customer",
            email="ai-customer@example.test",
            password="Strong-test-pass-123",
        )
        customer_role = Role.objects.get(
            company=self.company,
            slug="customer",
        )
        CompanyMembership.objects.create(
            user=customer_user,
            company=self.company,
            role=customer_role,
        )
        Customer.objects.create(
            company=self.company,
            first_name="AI",
            last_name="Customer",
            email=customer_user.email,
        )
        category = FAQCategory.objects.create(
            company=self.company,
            name="Account Help",
        )
        FAQArticle.objects.create(
            company=self.company,
            category=category,
            question="How do I reset my password?",
            answer="Use the password reset page.",
            is_published=True,
            created_by=self.admin,
        )
        generate.return_value = "Use the password reset page."

        self.client.force_authenticate(user=customer_user)
        response = self.client.post(
            self.base + "ai-support/",
            {"question": "How can I reset my password?"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["answer"],
            "Use the password reset page.",
        )
        self.assertIn(
            "How do I reset my password?",
            generate.call_args.kwargs["faq_context"],
        )
        self.assertEqual(Ticket.objects.filter(company=self.company).count(), 0)

    def test_sla_policy_creation(self):
        response = self.client.post(
            self.base + "admin/sla-policies/",
            {
                "name": "Standard",
                "priority": "medium",
                "first_response_minutes": 60,
                "resolution_minutes": 480,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            SLAPolicy.objects.filter(company=self.company).count(),
            1
        )

    def test_non_member_cannot_read_company_faqs(self):
        outsider = User.objects.create_user(
            username="faq-outsider",
            email="faq-outsider@example.test",
            password="Strong-test-pass-123",
        )
        self.client.force_authenticate(user=outsider)
        response = self.client.get(self.base + "faqs/")
        self.assertEqual(response.status_code, 403)

    def test_faqs_from_inactive_categories_are_not_published(self):
        category = FAQCategory.objects.create(
            company=self.company,
            name="Inactive category",
            is_active=False,
        )
        FAQArticle.objects.create(
            company=self.company,
            category=category,
            question="Hidden question?",
            answer="Hidden answer",
            is_published=True,
            created_by=self.admin,
        )
        response = self.client.get(self.base + "faqs/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_sla_policy_rejects_invalid_priority_and_boolean_values(self):
        invalid_priority = self.client.post(
            self.base + "admin/sla-policies/",
            {
                "name": "Invalid priority",
                "priority": ["urgent"],
                "first_response_minutes": 60,
                "resolution_minutes": 480,
            },
            format="json",
        )
        self.assertEqual(invalid_priority.status_code, 400)

        invalid_boolean = self.client.post(
            self.base + "admin/sla-policies/",
            {
                "name": "Invalid boolean",
                "priority": "medium",
                "first_response_minutes": 60,
                "resolution_minutes": 480,
                "is_active": "false",
            },
            format="json",
        )
        self.assertEqual(invalid_boolean.status_code, 400)

    def test_company_settings_are_scoped_and_persisted(self):
        response = self.client.patch(
            self.base + "admin/settings/",
            {"business_hours": {"timezone": "Asia/Kolkata"}},
            format="json",
        )
        self.assertEqual(response.status_code, 200)

        setting = CompanySetting.objects.get(
            company=self.company,
            key="business_hours"
        )
        self.assertEqual(setting.value["timezone"], "Asia/Kolkata")

        response = self.client.get(self.base + "admin/settings/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["business_hours"]["timezone"],
            "Asia/Kolkata"
        )

    def test_notification_list_only_returns_current_users_notifications(self):
        Notification.objects.create(
            company=self.company,
            recipient=self.admin,
            title="Test notification",
            body="Ticket updated",
            kind="ticket_status",
        )
        response = self.client.get(self.base + "notifications/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

        response = self.client.patch(
            self.base + "notifications/",
            {"ids": [response.data[0]["id"]]},
            format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            Notification.objects.get(recipient=self.admin).is_read
        )


from django.core.files.uploadedfile import SimpleUploadedFile
from api.models import (
    Customer,
    TicketCategory,
    Complaint,
    Ticket,
    ConversationMessage,
    MessageReadReceipt,
    TicketSLA,
    TicketFeedback,
    LiveChatSession,
    LiveChatMessageReadReceipt,
)


class ConversationAndFeedbackTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="module-admin",
            email="module-admin@example.test",
            password="Strong-test-pass-123"
        )
        self.customer_user = User.objects.create_user(
            username="module-customer",
            email="module-customer@example.test",
            password="Strong-test-pass-123"
        )
        self.agent = User.objects.create_user(
            username="module-agent",
            email="module-agent@example.test",
            password="Strong-test-pass-123"
        )
        self.company = create_company_with_admin(
            name="Module Test Co",
            slug="module-test-co",
            admin_user=self.admin
        )
        self.customer_role = Role.objects.get(
            company=self.company,
            slug="customer"
        )
        self.agent_role = Role.objects.get(
            company=self.company,
            slug="agent"
        )
        CompanyMembership.objects.create(
            user=self.customer_user,
            company=self.company,
            role=self.customer_role
        )
        CompanyMembership.objects.create(
            user=self.agent,
            company=self.company,
            role=self.agent_role
        )
        self.customer = Customer.objects.create(
            company=self.company,
            first_name="Module",
            last_name="Customer",
            email=self.customer_user.email,
        )
        self.category = TicketCategory.objects.create(
            company=self.company,
            name="General"
        )
        complaint = Complaint.objects.create(
            company=self.company,
            customer=self.customer,
            category=self.category,
            subject="Test ticket",
            description="Test description",
            status="accepted",
        )
        self.ticket = Ticket.objects.create(
            company=self.company,
            complaint=complaint,
            customer=self.customer,
            assigned_agent=self.agent,
            ticket_number="TKT-TEST-MODULE-01",
        )
        self.client = APIClient()
        self.base = f"/api/companies/{self.company.id}/"

    def test_reassigning_ticket_notifies_both_agents_once(self):
        new_agent = User.objects.create_user(
            username="replacement-agent",
            email="replacement-agent@example.test",
            password="Strong-test-pass-123",
        )
        CompanyMembership.objects.create(
            user=new_agent,
            company=self.company,
            role=self.agent_role,
        )
        self.client.force_authenticate(user=self.admin)
        url = self.base + f"admin/tickets/{self.ticket.id}/assign/"

        same_agent = self.client.patch(
            url,
            {"assigned_agent": self.agent.id},
            format="json",
        )
        self.assertEqual(same_agent.status_code, 200)
        self.assertEqual(
            Notification.objects.filter(ticket=self.ticket).count(),
            0,
        )

        reassigned = self.client.patch(
            url,
            {"assigned_agent": new_agent.id},
            format="json",
        )
        self.assertEqual(reassigned.status_code, 200)
        self.assertEqual(
            Notification.objects.filter(
                ticket=self.ticket,
                kind="ticket_assigned",
                recipient=new_agent,
            ).count(),
            1,
        )
        self.assertEqual(
            Notification.objects.filter(
                ticket=self.ticket,
                kind="ticket_reassigned",
                recipient=self.agent,
            ).count(),
            1,
        )

    def test_ticket_status_transitions_and_admin_agent_notification(self):
        self.client.force_authenticate(user=self.admin)
        admin_update = self.client.patch(
            self.base + f"admin/tickets/{self.ticket.id}/status/",
            {"status": "in_progress", "note": "Work started"},
            format="json",
        )
        self.assertEqual(admin_update.status_code, 200)
        self.assertTrue(
            Notification.objects.filter(
                ticket=self.ticket,
                recipient=self.agent,
                kind="ticket_status",
            ).exists()
        )

        self.client.force_authenticate(user=self.agent)
        invalid_transition = self.client.patch(
            self.base + f"agent/tickets/{self.ticket.id}/status/",
            {"status": "closed"},
            format="json",
        )
        self.assertEqual(invalid_transition.status_code, 400)

        resolved = self.client.patch(
            self.base + f"agent/tickets/{self.ticket.id}/status/",
            {"status": "resolved"},
            format="json",
        )
        self.assertEqual(resolved.status_code, 200)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, "resolved")

    def test_customer_agent_conversation_and_internal_note_visibility(self):
        self.client.force_authenticate(user=self.customer_user)
        response = self.client.post(
            self.base + f"tickets/{self.ticket.id}/messages/",
            {"message": "I need help"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)

        self.client.force_authenticate(user=self.agent)
        response = self.client.post(
            self.base + f"tickets/{self.ticket.id}/messages/",
            {
                "message": "Internal investigation note",
                "is_internal": True
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            ConversationMessage.objects.filter(ticket=self.ticket).count(),
            2
        )

        self.client.force_authenticate(user=self.customer_user)
        response = self.client.get(
            self.base + f"tickets/{self.ticket.id}/messages/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertFalse(response.data[0]["is_internal"])

    def test_customer_cannot_view_or_accept_agent_pending_complaints(self):
        self.client.force_authenticate(user=self.customer_user)
        response = self.client.get(self.base + "agent/complaints/")
        self.assertEqual(response.status_code, 403)

        response = self.client.post(
            self.base + "agent/complaints/accept/",
            {"complaint_id": self.ticket.complaint_id},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_active_agent_can_view_pending_complaints(self):
        self.client.force_authenticate(user=self.agent)
        response = self.client.get(self.base + "agent/complaints/")
        self.assertEqual(response.status_code, 200)

    def test_admin_view_does_not_mark_message_read_for_assigned_agent(self):
        self.client.force_authenticate(user=self.customer_user)
        url = self.base + f"tickets/{self.ticket.id}/messages/"
        created = self.client.post(
            url,
            {"message": "Please help with this issue"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        message_id = created.data["data"]["id"]

        # An administrator can view the conversation, but that must not
        # count as the assigned agent having read the customer's message.
        self.client.force_authenticate(user=self.admin)
        admin_response = self.client.get(url)
        self.assertEqual(admin_response.status_code, 200)
        self.assertTrue(
            MessageReadReceipt.objects.filter(
                message_id=message_id,
                reader=self.admin,
            ).exists()
        )
        self.assertFalse(
            MessageReadReceipt.objects.filter(
                message_id=message_id,
                reader=self.agent,
            ).exists()
        )

        self.client.force_authenticate(user=self.customer_user)
        customer_response = self.client.get(url)
        self.assertFalse(customer_response.data[0]["is_read"])

        self.client.force_authenticate(user=self.agent)
        agent_response = self.client.get(url)
        self.assertTrue(agent_response.data[0]["is_read"])

        self.client.force_authenticate(user=self.customer_user)
        sender_response = self.client.get(url)
        self.assertTrue(sender_response.data[0]["is_read"])
        self.assertIsNotNone(sender_response.data[0]["read_at"])

    def test_attachment_download_is_authorized_and_internal_files_stay_private(self):
        url = self.base + f"tickets/{self.ticket.id}/messages/"
        public_file = SimpleUploadedFile(
            "proof.png",
            b"\x89PNG\r\n\x1a\n" + b"test-image-data",
            content_type="image/png",
        )
        self.client.force_authenticate(user=self.customer_user)
        response = self.client.post(
            url,
            {"message": "See attached", "attachments": [public_file]},
            format="multipart",
        )
        self.assertEqual(response.status_code, 201)
        attachment_id = response.data["data"]["attachments"][0]["id"]
        download_url = (
            self.base
            + f"tickets/{self.ticket.id}/attachments/{attachment_id}/"
        )

        self.client.force_authenticate(user=self.agent)
        download = self.client.get(download_url)
        self.assertEqual(download.status_code, 200)

        outsider = User.objects.create_user(
            username="outsider",
            email="outsider@example.test",
            password="Strong-test-pass-123",
        )
        self.client.force_authenticate(user=outsider)
        denied = self.client.get(download_url)
        self.assertEqual(denied.status_code, 404)

        internal_file = SimpleUploadedFile(
            "internal.png",
            b"\x89PNG\r\n\x1a\n" + b"internal-image",
            content_type="image/png",
        )
        self.client.force_authenticate(user=self.agent)
        internal = self.client.post(
            url,
            {
                "message": "Staff-only attachment",
                "is_internal": True,
                "attachments": [internal_file],
            },
            format="multipart",
        )
        self.assertEqual(internal.status_code, 201)
        internal_attachment_id = internal.data["data"]["attachments"][0]["id"]
        internal_download_url = (
            self.base
            + f"tickets/{self.ticket.id}/attachments/{internal_attachment_id}/"
        )

        self.client.force_authenticate(user=self.customer_user)
        internal_download = self.client.get(internal_download_url)
        self.assertEqual(internal_download.status_code, 404)

    def test_attachment_extension_cannot_spoof_file_content(self):
        self.client.force_authenticate(user=self.customer_user)
        response = self.client.post(
            self.base + f"tickets/{self.ticket.id}/messages/",
            {
                "message": "Spoofed attachment",
                "attachments": [
                    SimpleUploadedFile(
                        "fake.pdf",
                        b"not a PDF document",
                        content_type="application/pdf",
                    )
                ],
            },
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)

    def test_internal_note_does_not_satisfy_first_response_sla(self):
        policy = SLAPolicy.objects.create(
            company=self.company,
            name="Conversation SLA",
            priority="medium",
            first_response_minutes=30,
            resolution_minutes=240,
        )
        TicketSLA.objects.create(
            ticket=self.ticket,
            policy=policy,
            response_due_at=timezone.now() + timedelta(minutes=30),
            resolution_due_at=timezone.now() + timedelta(minutes=240),
        )
        url = self.base + f"tickets/{self.ticket.id}/messages/"

        self.client.force_authenticate(user=self.agent)
        internal_response = self.client.post(
            url,
            {"message": "Internal investigation", "is_internal": True},
            format="json",
        )
        self.assertEqual(internal_response.status_code, 201)
        self.ticket.sla.refresh_from_db()
        self.assertIsNone(self.ticket.sla.first_responded_at)

        public_response = self.client.post(
            url,
            {"message": "We are working on your issue"},
            format="json",
        )
        self.assertEqual(public_response.status_code, 201)
        self.ticket.sla.refresh_from_db()
        self.assertIsNotNone(self.ticket.sla.first_responded_at)

    def test_sla_breach_command_notifies_once(self):
        policy = SLAPolicy.objects.create(
            company=self.company,
            name="Overdue SLA",
            priority="medium",
            first_response_minutes=1,
            resolution_minutes=2,
        )
        now = timezone.now()
        sla = TicketSLA.objects.create(
            ticket=self.ticket,
            policy=policy,
            response_due_at=now - timedelta(minutes=5),
            resolution_due_at=now - timedelta(minutes=10),
        )

        call_command("process_sla_breaches")
        sla.refresh_from_db()
        self.assertIsNotNone(sla.first_response_breached_at)
        self.assertIsNotNone(sla.resolution_breached_at)

        first_count = Notification.objects.filter(
            ticket=self.ticket,
            kind="sla_breach",
        ).count()
        self.assertEqual(first_count, 4)

        call_command("process_sla_breaches")
        second_count = Notification.objects.filter(
            ticket=self.ticket,
            kind="sla_breach",
        ).count()
        self.assertEqual(second_count, first_count)

    def test_feedback_requires_closed_ticket_and_one_rating(self):
        self.ticket.status = "closed"
        self.ticket.save(update_fields=["status"])

        self.client.force_authenticate(user=self.customer_user)
        url = self.base + f"tickets/{self.ticket.id}/feedback/"

        response = self.client.post(
            url,
            {"rating": 5, "comment": "Helpful"},
            format="json"
        )
        self.assertEqual(response.status_code, 201)

        response = self.client.post(
            url,
            {"rating": 4},
            format="json"
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            TicketFeedback.objects.filter(ticket=self.ticket).count(),
            1
        )


class LiveChatAPITests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="livechat-admin",
            email="livechat-admin@example.test",
            password="Strong-test-pass-123",
        )
        self.agent = User.objects.create_user(
            username="livechat-agent",
            email="livechat-agent@example.test",
            password="Strong-test-pass-123",
        )
        self.customer = User.objects.create_user(
            username="livechat-customer",
            email="livechat-customer@example.test",
            password="Strong-test-pass-123",
        )
        self.company = create_company_with_admin(
            name="Live Chat Test Co",
            slug="live-chat-test-co",
            admin_user=self.admin,
        )
        CompanyMembership.objects.create(
            user=self.agent,
            company=self.company,
            role=Role.objects.get(company=self.company, slug="agent"),
        )
        CompanyMembership.objects.create(
            user=self.customer,
            company=self.company,
            role=Role.objects.get(company=self.company, slug="customer"),
        )
        self.client = APIClient()
        self.base = f"/api/companies/{self.company.id}/live-chat/"

    def test_customer_agent_live_chat_flow_and_read_receipts(self):
        self.client.force_authenticate(user=self.customer)
        started = self.client.post(
            self.base,
            {"subject": "Need help with my account"},
            format="json",
        )
        self.assertEqual(started.status_code, 201)
        session_id = started.data["session"]["id"]
        session_url = self.base + f"{session_id}/"

        duplicate = self.client.post(
            self.base,
            {"subject": "Another chat"},
            format="json",
        )
        self.assertEqual(duplicate.status_code, 409)

        self.client.force_authenticate(user=self.agent)
        waiting = self.client.get(self.base)
        self.assertEqual(waiting.status_code, 200)
        self.assertEqual(waiting.data[0]["id"], session_id)

        accepted = self.client.patch(
            session_url + "accept/",
            {},
            format="json",
        )
        self.assertEqual(accepted.status_code, 200)
        self.assertEqual(accepted.data["session"]["status"], "active")

        self.client.force_authenticate(user=self.customer)
        customer_message = self.client.post(
            session_url + "messages/",
            {"message": "I cannot sign in."},
            format="json",
        )
        self.assertEqual(customer_message.status_code, 201)
        message_id = customer_message.data["data"]["id"]

        self.client.force_authenticate(user=self.agent)
        agent_messages = self.client.get(session_url + "messages/")
        self.assertEqual(agent_messages.status_code, 200)
        self.assertTrue(agent_messages.data[0]["is_read"])
        self.assertTrue(
            LiveChatMessageReadReceipt.objects.filter(
                message_id=message_id,
                reader=self.agent,
            ).exists()
        )

        self.client.force_authenticate(user=self.customer)
        sender_messages = self.client.get(session_url + "messages/")
        self.assertTrue(sender_messages.data[0]["is_read"])

        self.client.force_authenticate(user=self.agent)
        agent_reply = self.client.post(
            session_url + "messages/",
            {"message": "I can help you with that."},
            format="json",
        )
        self.assertEqual(agent_reply.status_code, 201)

        self.client.force_authenticate(user=self.customer)
        customer_messages = self.client.get(session_url + "messages/")
        self.assertTrue(customer_messages.data[1]["is_read"])

        self.client.force_authenticate(user=self.agent)
        agent_refresh = self.client.get(session_url + "messages/")
        self.assertTrue(agent_refresh.data[1]["is_read"])

        ended = self.client.patch(
            session_url + "end/",
            {},
            format="json",
        )
        self.assertEqual(ended.status_code, 200)
        self.assertEqual(ended.data["session"]["status"], "ended")

        after_end = self.client.post(
            session_url + "messages/",
            {"message": "This should fail"},
            format="json",
        )
        self.assertEqual(after_end.status_code, 409)

    def test_live_chat_is_isolated_from_other_companies(self):
        self.client.force_authenticate(user=self.customer)
        started = self.client.post(
            self.base,
            {"subject": "Private chat"},
            format="json",
        )
        session_id = started.data["session"]["id"]

        outsider = User.objects.create_user(
            username="livechat-outsider",
            email="livechat-outsider@example.test",
            password="Strong-test-pass-123",
        )
        self.client.force_authenticate(user=outsider)
        response = self.client.get(
            self.base + f"{session_id}/messages/"
        )
        self.assertEqual(response.status_code, 404)

