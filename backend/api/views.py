
# =====================================================
# DJANGO IMPORTS
# =====================================================

from django.db import transaction
from django.http import FileResponse
from django.db.models import Count, Avg
from django.utils import timezone
from django.utils.text import slugify
from django.contrib.auth.models import User


# =====================================================
# DJANGO REST FRAMEWORK IMPORTS
# =====================================================

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.throttling import ScopedRateThrottle


# =====================================================
# PROJECT MODEL IMPORTS
# =====================================================

from api.models import (
    Company,
    CompanyMembership,
    Customer,
    Complaint,
    Ticket,
    TicketCategory,
    TicketStatusHistory,
    ConversationMessage,
    MessageReadReceipt,
    ConversationAttachment,
    Role,
    FAQCategory,
    FAQArticle,
    SLAPolicy,
    TicketSLA,
    Notification,
    TicketFeedback,
    AuditLog,
    CompanySetting,


)


# =====================================================
# PROJECT SERIALIZER IMPORTS
# =====================================================

from api.serializers import (
    RegisterSerializer,
    LoginSerializer,
    GoogleLoginSerializer,
    CompanyJoinSerializer,
    ComplaintSerializer,
    CustomerSerializer,
    AgentCreateSerializer,
    AgentUpdateSerializer,
    TicketCategorySerializer,
    TicketAssignmentSerializer,
    TicketStatusUpdateSerializer,
)


# =====================================================
# PERMISSION IMPORTS
# =====================================================

from api.permissions import (
    HasCompanyPermission,
    IsCompanyAdmin,
)


# =====================================================
# SERVICE IMPORTS
# =====================================================

from api.services.authorization_service import (
    create_company_with_admin,
    join_company_as_customer,
)

from api.services.ticket_service import (
    accept_complaint_and_create_ticket,
    update_ticket_status,
)

from api.services.platform_service import (
    write_audit,
    notify_ticket_customer,
    create_notification,
)

from api.services.google_auth_service import (
    authenticate_google_user,
    GoogleAuthError,
)

from api.services.gemini_service import (
    generate_ai_response,
    get_company_faq_context,
    GeminiServiceError,
)

# =====================================================
# HELPER FUNCTIONS
# =====================================================

def membership_for(user, company_id):
    return CompanyMembership.objects.select_related("role", "company").filter(
        user=user,
        company_id=company_id,
        is_active=True,
        company__is_active=True,
    ).first()


def admin_required(user, company_id):
    membership = membership_for(user, company_id)
    return (
        membership
        if membership and membership.role.slug == "company_admin"
        else None
    )


def audit(
    company_id,
    actor,
    action,
    resource_type,
    resource_id="",
    details=None,
    request=None,
):
    ip = request.META.get("REMOTE_ADDR") if request else None

    AuditLog.objects.create(
        company_id=company_id,
        actor=actor,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        details=details or {},
        ip_address=ip,
    )


# =====================================================
# 1. GOOGLE LOGIN API
# =====================================================

class GoogleLoginView(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = GoogleLoginSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        google_token = serializer.validated_data["id_token"]

        try:
            user, created = authenticate_google_user(google_token)
            selected_membership = None
            company_id = serializer.validated_data.get("company_id")

            if company_id is not None:
                selected_membership, _membership_created = (
                    join_company_as_customer(
                        user=user,
                        company_id=company_id,
                    )
                )

            memberships = list(
                CompanyMembership.objects.filter(
                    user=user,
                    is_active=True,
                    company__is_active=True,
                ).select_related("company", "role")
            )
            refresh = RefreshToken.for_user(user)

            return Response({
                "message": "Google login successful",
                "user_created": created,
                "requires_company_selection": not bool(memberships),
                "selected_company": (
                    {
                        "id": selected_membership.company_id,
                        "name": selected_membership.company.name,
                        "role": selected_membership.role.slug,
                    }
                    if selected_membership else None
                ),
                "companies": [
                    {
                        "id": item.company_id,
                        "name": item.company.name,
                        "role": item.role.slug,
                    }
                    for item in memberships
                ],
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                },
                "tokens": {
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                },
            }, status=status.HTTP_200_OK)

        except GoogleAuthError as error:
            return Response(
                {"error": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except ValidationError as error:
            return Response(
                {"error": error.detail},
                status=status.HTTP_400_BAD_REQUEST,
            )


class CompanyJoinView(APIView):
    """Allow an authenticated account to join an active company as a customer."""

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = CompanyJoinSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            membership, created = join_company_as_customer(
                user=request.user,
                company_id=serializer.validated_data["company_id"],
            )
        except ValidationError as error:
            return Response(
                {"error": error.detail},
                status=status.HTTP_400_BAD_REQUEST,
            )

        audit(
            membership.company_id,
            request.user,
            "company.customer_joined",
            "CompanyMembership",
            membership.id,
            {"role": membership.role.slug},
            request,
        )

        return Response(
            {
                "message": (
                    "Joined company successfully."
                    if created else "You are already a customer of this company."
                ),
                "company": {
                    "id": membership.company_id,
                    "name": membership.company.name,
                    "role": membership.role.slug,
                },
            },
            status=(
                status.HTTP_201_CREATED
                if created else status.HTTP_200_OK
            ),
        )


# =====================================================
# 2. COMPANY REGISTRATION API
# =====================================================

class CompanyRegisterView(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        company_name = str(
            request.data.get("company_name", "")
        ).strip()

        requested_slug = str(
            request.data.get("company_slug", "")
        ).strip()

        slug = slugify(requested_slug or company_name)

        if not company_name:
            return Response(
                {"company_name": ["This field is required."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(company_name) > 150 or not slug or len(slug) > 160:
            return Response(
                {"error": "Provide a valid company name and company slug."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if Company.objects.filter(slug=slug).exists():
            return Response(
                {"company_slug": ["This company URL is already registered."]},
                status=status.HTTP_409_CONFLICT,
            )

        serializer = RegisterSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        admin_user = serializer.save()

        company = create_company_with_admin(
            name=company_name,
            slug=slug,
            admin_user=admin_user,
        )

        audit(
            company.id,
            admin_user,
            "company.created",
            "Company",
            company.id,
            {"slug": company.slug},
            request,
        )

        return Response({
            "message": "Company registered successfully. Please log in to continue.",
            "company": {
                "id": company.id,
                "name": company.name,
                "slug": company.slug,
            },
            "admin": {
                "id": admin_user.id,
                "username": admin_user.username,
                "email": admin_user.email,
                "role": "company_admin",
            },
        }, status=status.HTTP_201_CREATED)


# =====================================================
# 3. CUSTOMER REGISTRATION API
# =====================================================

class RegisterView(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            company_id = request.data.get("company_id")
            companies = Company.objects.filter(is_active=True)

            if company_id not in (None, ""):
                company = companies.get(id=company_id)
            else:
                company = companies.get(slug="demo-company")

            customer_role = Role.objects.get(
                company=company,
                slug="customer",
            )

        except (
            Company.DoesNotExist,
            Role.DoesNotExist,
            ValueError,
            TypeError,
        ):
            return Response(
                {"error": "Company or customer role not found."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = serializer.save()

        CompanyMembership.objects.update_or_create(
            user=user,
            company=company,
            defaults={
                "role": customer_role,
                "is_active": True,
            },
        )

        customer, _customer_created = Customer.objects.get_or_create(
            company=company,
            email=user.email,
            defaults={
                "first_name": user.first_name or user.username,
                "last_name": user.last_name or "Customer",
            },
        )
        audit(
            company.id,
            user,
            "customer.registered",
            "Customer",
            customer.id,
            request=request,
        )

        return Response({
            "message": "Registration successful",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
            },
            "company": company.name,
            "role": "customer",
        }, status=status.HTTP_201_CREATED)


# =====================================================
# 4. USER LOGIN API
# =====================================================

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]

        user = User.objects.filter(
            email__iexact=email,
            is_active=True,
        ).first()

        if user is None or not user.check_password(password):
            return Response(
                {"error": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        memberships = list(
            CompanyMembership.objects.filter(
                user=user,
                is_active=True,
                company__is_active=True,
            ).select_related("company", "role")
        )
        refresh = RefreshToken.for_user(user)

        return Response({
            "message": "Login successful",
            "requires_company_selection": not bool(memberships),
            "companies": [
                {
                    "id": item.company_id,
                    "name": item.company.name,
                    "role": item.role.slug,
                }
                for item in memberships
            ],
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
            },
            "tokens": {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
        }, status=status.HTTP_200_OK)


# =====================================================
# 5. CUSTOMER COMPLAINT CREATION API
# =====================================================

class CustomerComplaintCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_id):
        membership = CompanyMembership.objects.filter(
            user=request.user, company_id=company_id,
            company__is_active=True, is_active=True, role__slug="customer",
        ).first()
        if membership is None:
            return Response({"error": "You are not an active customer of this company."}, status=status.HTTP_403_FORBIDDEN)
        customer = Customer.objects.filter(
            company_id=company_id, email__iexact=request.user.email, is_active=True,
        ).first()
        if customer is None:
            return Response({"error": "Customer record not found for this company."}, status=status.HTTP_404_NOT_FOUND)
        complaints = Complaint.objects.filter(
            company_id=company_id, customer=customer, status="pending",
        ).select_related("category").order_by("-created_at")
        return Response([{
            "id": item.id, "subject": item.subject, "description": item.description,
            "category": item.category.name, "status": item.status, "created_at": item.created_at,
        } for item in complaints], status=status.HTTP_200_OK)

    @transaction.atomic
    def post(self, request, company_id):
        membership = CompanyMembership.objects.filter(
            user=request.user,
            company_id=company_id,
            company__is_active=True,
            is_active=True,
            role__slug="customer",
        ).select_related("company").first()

        if membership is None:
            return Response(
                {"error": "You are not an active customer of this company."},
                status=status.HTTP_403_FORBIDDEN,
            )

        customer = Customer.objects.filter(
            company_id=company_id,
            email__iexact=request.user.email,
            is_active=True,
        ).first()

        if customer is None:
            return Response(
                {"error": "Customer record not found for this company."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ComplaintSerializer(
            data=request.data,
            context={"company_id": company_id},
        )

        if serializer.is_valid():
            complaint = serializer.save(
                company=membership.company,
                customer=customer,
            )
            audit(
                company_id,
                request.user,
                "complaint.created",
                "Complaint",
                complaint.id,
                {"subject": complaint.subject},
                request,
            )

            return Response({
                "message": "Complaint submitted successfully",
                "complaint_id": complaint.id,
                "category": {
                    "id": complaint.category.id,
                    "name": complaint.category.name,
                },
                "status": complaint.status,
            }, status=status.HTTP_201_CREATED)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )


# =====================================================
# 6. AGENT PENDING COMPLAINTS API
# =====================================================

class AgentPendingComplaintsView(APIView):
    permission_classes = [IsAuthenticated, HasCompanyPermission]
    required_permission = "tickets.view"

    def get(self, request, company_id):
        membership = CompanyMembership.objects.select_related("role").filter(
            user=request.user,
            company_id=company_id,
            company__is_active=True,
            is_active=True,
            role__slug="agent",
        ).first()

        if membership is None:
            return Response(
                {"error": "Active agent membership is required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        complaints = Complaint.objects.filter(
            company_id=company_id,
            company__is_active=True,
            status="pending",
        ).values(
            "id",
            "subject",
            "description",
            "customer__first_name",
            "customer__last_name",
            "created_at",
        )

        return Response(
            list(complaints),
            status=status.HTTP_200_OK,
        )

# =====================================================
# 7. AGENT ACCEPT COMPLAINT API
# =====================================================

class AgentAcceptComplaintView(APIView):
    permission_classes = [IsAuthenticated, HasCompanyPermission]
    required_permission = "tickets.create"

    def post(self, request, company_id):
        membership = CompanyMembership.objects.select_related("role").filter(
            user=request.user,
            company_id=company_id,
            company__is_active=True,
            is_active=True,
            role__slug="agent",
        ).first()

        if membership is None:
            return Response(
                {"error": "Active agent membership is required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        complaint_id = request.data.get("complaint_id")

        if not complaint_id:
            return Response(
                {"error": "complaint_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            complaint_id = int(complaint_id)
        except (ValueError, TypeError):
            return Response(
                {"error": "complaint_id must be a valid integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            ticket = accept_complaint_and_create_ticket(
                complaint_id=complaint_id,
                company_id=company_id,
                agent=request.user,
            )

        except ValidationError as error:
            return Response(
                {"error": error.detail},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "ticket_id": ticket.id,
                "ticket_number": ticket.ticket_number,
            },
            status=status.HTTP_201_CREATED,
        )
# =====================================================
# 8. CUSTOMER TICKET LIST API
# =====================================================

class CustomerTicketListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_id):
        membership = CompanyMembership.objects.filter(
            user=request.user,
            company_id=company_id,
            company__is_active=True,
            is_active=True,
            role__slug="customer",
        ).first()

        if membership is None:
            return Response(
                {"error": "You are not an active customer of this company."},
                status=status.HTTP_403_FORBIDDEN,
            )

        customer = Customer.objects.filter(
            company_id=company_id,
            email__iexact=request.user.email,
            is_active=True,
        ).first()

        if customer is None:
            return Response(
                {"error": "Customer record not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        tickets = Ticket.objects.filter(
            company_id=company_id,
            customer=customer,
        ).prefetch_related(
            "status_history__changed_by"
        ).order_by("-created_at")

        data = []

        for ticket in tickets:
            data.append({
                "id": ticket.id,
                "ticket_number": ticket.ticket_number,
                "subject": ticket.complaint.subject,
                "category": ticket.complaint.category.name,
                "priority": ticket.priority,
                "status": ticket.status,
                "created_at": ticket.created_at,
                "status_history": [{
                    "old_status": item.old_status or None,
                    "new_status": item.new_status,
                    "note": item.note,
                    "changed_by": (
                        item.changed_by.username if item.changed_by else None
                    ),
                    "changed_at": item.created_at,
                } for item in ticket.status_history.all()],
            })

        return Response(data, status=status.HTTP_200_OK)


# =====================================================
# 9. ADMIN AGENT LIST AND CREATE API
# =====================================================

class AdminAgentListView(APIView):
    permission_classes = [IsAuthenticated, IsCompanyAdmin]

    def get(self, request, company_id):
        agents = CompanyMembership.objects.filter(
            company_id=company_id,
            company__is_active=True,
            is_active=True,
            role__slug="agent",
        ).select_related("user", "role")

        data = [{
            "user_id": item.user.id,
            "username": item.user.username,
            "email": item.user.email,
            "first_name": item.user.first_name,
            "last_name": item.user.last_name,
            "role": item.role.name,
            "is_active": item.is_active,
        } for item in agents]

        return Response(data, status=status.HTTP_200_OK)

    @transaction.atomic
    def post(self, request, company_id):
        company = Company.objects.filter(
            id=company_id,
            is_active=True,
        ).first()

        if company is None:
            return Response(
                {"error": "Active company not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        agent_role = Role.objects.filter(
            company=company,
            slug="agent",
        ).first()

        if agent_role is None:
            return Response(
                {"error": "Agent role not found for this company."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = AgentCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        validated_data = serializer.validated_data

        password = validated_data.pop("password")
        validated_data.pop("confirm_password")

        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=password,
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
        )

        membership = CompanyMembership.objects.create(
            user=user,
            company=company,
            role=agent_role,
            is_active=True,
        )
        audit(
            company_id,
            request.user,
            "agent.created",
            "User",
            user.id,
            {"email": user.email},
            request,
        )

        return Response({
            "message": "Agent created successfully.",
            "agent": {
                "user_id": user.id,
                "username": user.username,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "role": membership.role.name,
                "company_id": company.id,
                "is_active": membership.is_active,
            },
        }, status=status.HTTP_201_CREATED)


# =====================================================
# 10. ADMIN AGENT DETAIL, UPDATE AND STATUS API
# =====================================================

class AdminAgentDetailView(APIView):
    permission_classes = [IsAuthenticated, IsCompanyAdmin]

    def get_agent(self, company_id, agent_id):
        return CompanyMembership.objects.filter(
            user_id=agent_id,
            company_id=company_id,
            company__is_active=True,
            role__slug="agent",
        ).select_related("user", "role").first()

    def get(self, request, company_id, agent_id):
        membership = self.get_agent(company_id, agent_id)

        if membership is None:
            return Response(
                {"error": "Agent not found in this company."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response({
            "user_id": membership.user.id,
            "username": membership.user.username,
            "email": membership.user.email,
            "first_name": membership.user.first_name,
            "last_name": membership.user.last_name,
            "role": membership.role.name,
            "company_id": company_id,
            "is_active": membership.is_active,
        }, status=status.HTTP_200_OK)

    def put(self, request, company_id, agent_id):
        return self.update_agent(
            request,
            company_id,
            agent_id,
            partial=False,
        )

    @transaction.atomic
    def patch(self, request, company_id, agent_id):
        if "is_active" in request.data:
            membership = self.get_agent(company_id, agent_id)

            if membership is None:
                return Response(
                    {"error": "Agent not found in this company."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            is_active = request.data["is_active"]

            if not isinstance(is_active, bool):
                return Response(
                    {"error": "is_active must be true or false."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            membership.is_active = is_active
            membership.save(update_fields=["is_active"])
            audit(
                company_id,
                request.user,
                "agent.activated" if is_active else "agent.deactivated",
                "User",
                membership.user_id,
                request=request,
            )

            return Response({
                "message": (
                    "Agent activated successfully."
                    if is_active
                    else "Agent deactivated successfully."
                ),
                "user_id": membership.user.id,
                "username": membership.user.username,
                "is_active": membership.is_active,
            }, status=status.HTTP_200_OK)

        return self.update_agent(
            request,
            company_id,
            agent_id,
            partial=True,
        )

    @transaction.atomic
    def update_agent(self, request, company_id, agent_id, partial):
        membership = self.get_agent(company_id, agent_id)

        if membership is None:
            return Response(
                {"error": "Agent not found in this company."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = AgentUpdateSerializer(
            membership.user,
            data=request.data,
            partial=partial,
            context={"user": membership.user},
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        for field, value in serializer.validated_data.items():
            setattr(membership.user, field, value)

        membership.user.save()
        audit(
            company_id,
            request.user,
            "agent.updated",
            "User",
            membership.user_id,
            {"updated_fields": sorted(serializer.validated_data.keys())},
            request,
        )

        return Response({
            "message": "Agent updated successfully.",
            "agent": {
                "user_id": membership.user.id,
                "username": membership.user.username,
                "email": membership.user.email,
                "first_name": membership.user.first_name,
                "last_name": membership.user.last_name,
                "role": membership.role.name,
                "company_id": company_id,
                "is_active": membership.is_active,
            },
        }, status=status.HTTP_200_OK)


# =====================================================
# 11. ADMIN CUSTOMER LIST AND CREATE API
# =====================================================

class AdminCustomerListView(APIView):
    permission_classes = [IsAuthenticated, IsCompanyAdmin]

    def get(self, request, company_id):
        customers = Customer.objects.filter(
            company_id=company_id,
            company__is_active=True,
        ).order_by("-created_at")

        serializer = CustomerSerializer(
            customers,
            many=True,
            context={"company_id": company_id},
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def post(self, request, company_id):
        if not Company.objects.filter(
            id=company_id,
            is_active=True,
        ).exists():
            return Response(
                {"error": "Active company not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = CustomerSerializer(
            data=request.data,
            context={"company_id": company_id},
        )

        if serializer.is_valid():
            customer = serializer.save(company_id=company_id)
            audit(
                company_id,
                request.user,
                "customer.created",
                "Customer",
                customer.id,
                {"email": customer.email},
                request,
            )

            return Response({
                "message": "Customer created successfully.",
                "customer": CustomerSerializer(customer).data,
            }, status=status.HTTP_201_CREATED)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )


# =====================================================
# 12. ADMIN CUSTOMER DETAIL AND UPDATE API
# =====================================================

class AdminCustomerDetailView(APIView):
    permission_classes = [IsAuthenticated, IsCompanyAdmin]

    def get_customer(self, company_id, customer_id):
        return Customer.objects.filter(
            id=customer_id,
            company_id=company_id,
            company__is_active=True,
        ).first()

    def get(self, request, company_id, customer_id):
        customer = self.get_customer(company_id, customer_id)

        if customer is None:
            return Response(
                {"error": "Customer not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = CustomerSerializer(customer)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    def put(self, request, company_id, customer_id):
        return self.update_customer(
            request,
            company_id,
            customer_id,
            partial=False,
        )

    def patch(self, request, company_id, customer_id):
        return self.update_customer(
            request,
            company_id,
            customer_id,
            partial=True,
        )

    @transaction.atomic
    def update_customer(self, request, company_id, customer_id, partial):
        customer = self.get_customer(company_id, customer_id)

        if customer is None:
            return Response(
                {"error": "Customer not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = CustomerSerializer(
            customer,
            data=request.data,
            partial=partial,
            context={"company_id": company_id},
        )

        if serializer.is_valid():
            customer = serializer.save()
            audit(
                company_id,
                request.user,
                "customer.updated",
                "Customer",
                customer.id,
                {"updated_fields": sorted(serializer.validated_data.keys())},
                request,
            )

            return Response({
                "message": "Customer updated successfully.",
                "customer": serializer.data,
            }, status=status.HTTP_200_OK)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )


# =====================================================
# 13. ADMIN CUSTOMER HISTORY API
# =====================================================

class AdminCustomerHistoryView(APIView):
    permission_classes = [IsAuthenticated, IsCompanyAdmin]

    def get(self, request, company_id, customer_id):
        customer = Customer.objects.filter(
            id=customer_id,
            company_id=company_id,
            company__is_active=True,
        ).first()

        if customer is None:
            return Response(
                {"error": "Customer not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        complaints = Complaint.objects.filter(
            company_id=company_id,
            customer=customer,
        ).order_by("-created_at")

        tickets = Ticket.objects.filter(
            company_id=company_id,
            customer=customer,
        ).select_related(
            "assigned_agent",
            "complaint",
        ).order_by("-created_at")

        complaint_data = [{
            "id": item.id,
            "subject": item.subject,
            "description": item.description,
            "status": item.status,
            "created_at": item.created_at,
        } for item in complaints]

        ticket_data = [{
            "id": item.id,
            "ticket_number": item.ticket_number,
            "status": item.status,
            "assigned_agent": (
                item.assigned_agent.username
                if item.assigned_agent else None
            ),
            "complaint_id": item.complaint_id,
            "created_at": item.created_at,
        } for item in tickets]

        return Response({
            "customer": {
                "id": customer.id,
                "name": f"{customer.first_name} {customer.last_name}",
                "email": customer.email,
                "is_active": customer.is_active,
            },
            "total_complaints": len(complaint_data),
            "total_tickets": len(ticket_data),
            "complaints": complaint_data,
            "tickets": ticket_data,
        }, status=status.HTTP_200_OK)


# =====================================================
# 14. ADMIN COMPLAINT LIST API
# =====================================================

class AdminComplaintListView(APIView):
    permission_classes = [IsAuthenticated, IsCompanyAdmin]

    def get(self, request, company_id):
        complaints = Complaint.objects.filter(
            company_id=company_id,
            company__is_active=True,
        ).select_related(
            "customer",
            "category",
        ).order_by("-created_at")

        data = [{
            "id": item.id,
            "subject": item.subject,
            "description": item.description,
            "status": item.status,
            "customer_id": item.customer.id,
            "customer_name": (
                f"{item.customer.first_name} {item.customer.last_name}"
            ),
            "category_id": item.category_id,
            "category_name": (
                item.category.name if item.category else None
            ),
            "created_at": item.created_at,
        } for item in complaints]

        return Response(
            data,
            status=status.HTTP_200_OK,
        )


# =====================================================
# 15. ADMIN TICKET LIST API
# =====================================================

class AdminTicketListView(APIView):
    permission_classes = [IsAuthenticated, IsCompanyAdmin]

    def get(self, request, company_id):
        tickets = Ticket.objects.filter(
            company_id=company_id,
            company__is_active=True,
        ).select_related(
            "customer",
            "assigned_agent",
        ).prefetch_related(
            "status_history__changed_by",
        ).order_by("-created_at")

        data = [{
            "id": item.id,
            "ticket_number": item.ticket_number,
            "subject": item.complaint.subject,
            "category": item.complaint.category.name,
            "priority": item.priority,
            "description": item.complaint.description,
            "status": item.status,
            "customer_id": item.customer.id,
            "customer_name": (
                f"{item.customer.first_name} {item.customer.last_name}"
            ),
            "assigned_agent_id": (
                item.assigned_agent.id if item.assigned_agent else None
            ),
            "assigned_agent": (
                item.assigned_agent.username
                if item.assigned_agent else None
            ),
            "created_at": item.created_at,
            "status_history": [{
                "old_status": history.old_status or None,
                "new_status": history.new_status,
                "note": history.note,
                "changed_by": (
                    history.changed_by.username
                    if history.changed_by else None
                ),
                "changed_at": history.created_at,
            } for history in item.status_history.all()],
        } for item in tickets]

        return Response(
            data,
            status=status.HTTP_200_OK,
        )


# =====================================================
# CUSTOMER/AGENT TICKET CATEGORY OPTIONS
# =====================================================

class TicketCategoryOptionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_id):
        if not membership_for(request.user, company_id):
            return Response(
                {"error": "Active company membership required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        categories = TicketCategory.objects.filter(
            company_id=company_id,
            company__is_active=True,
            is_active=True,
        ).order_by("name").values("id", "name", "description")

        return Response(list(categories), status=status.HTTP_200_OK)


# =====================================================
# 16. ADMIN TICKET CATEGORY LIST AND CREATE API
# =====================================================

class AdminTicketCategoryListView(APIView):
    permission_classes = [IsAuthenticated, IsCompanyAdmin]

    def get(self, request, company_id):
        categories = TicketCategory.objects.filter(
            company_id=company_id,
            company__is_active=True,
        ).order_by("name")

        serializer = TicketCategorySerializer(
            categories,
            many=True,
            context={"company_id": company_id},
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def post(self, request, company_id):
        company = Company.objects.filter(
            id=company_id,
            is_active=True,
        ).first()

        if company is None:
            return Response(
                {"error": "Active company not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TicketCategorySerializer(
            data=request.data,
            context={"company_id": company_id},
        )

        if serializer.is_valid():
            category = serializer.save(company=company)
            audit(
                company_id,
                request.user,
                "ticket_category.created",
                "TicketCategory",
                category.id,
                {"name": category.name},
                request,
            )

            return Response({
                "message": "Ticket category created successfully.",
                "category": TicketCategorySerializer(category).data,
            }, status=status.HTTP_201_CREATED)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )


# =====================================================
# 17. ADMIN TICKET CATEGORY DETAIL AND UPDATE API
# =====================================================

class AdminTicketCategoryDetailView(APIView):
    permission_classes = [IsAuthenticated, IsCompanyAdmin]

    def get_category(self, company_id, category_id):
        return TicketCategory.objects.filter(
            id=category_id,
            company_id=company_id,
            company__is_active=True,
        ).first()

    def get(self, request, company_id, category_id):
        category = self.get_category(company_id, category_id)

        if category is None:
            return Response(
                {"error": "Ticket category not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TicketCategorySerializer(category)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    def put(self, request, company_id, category_id):
        return self.update_category(
            request,
            company_id,
            category_id,
            partial=False,
        )

    def patch(self, request, company_id, category_id):
        return self.update_category(
            request,
            company_id,
            category_id,
            partial=True,
        )

    @transaction.atomic
    def update_category(self, request, company_id, category_id, partial):
        category = self.get_category(company_id, category_id)

        if category is None:
            return Response(
                {"error": "Ticket category not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TicketCategorySerializer(
            category,
            data=request.data,
            partial=partial,
            context={"company_id": company_id},
        )

        if serializer.is_valid():
            category = serializer.save()
            audit(
                company_id,
                request.user,
                "ticket_category.updated",
                "TicketCategory",
                category.id,
                {"updated_fields": sorted(serializer.validated_data.keys())},
                request,
            )

            message = "Ticket category updated successfully."

            if "is_active" in serializer.validated_data:
                if serializer.validated_data["is_active"]:
                    message = "Ticket category activated successfully."
                else:
                    message = "Ticket category deactivated successfully."

            return Response({
                "message": message,
                "category": serializer.data,
            }, status=status.HTTP_200_OK)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )


# =====================================================
# 18. ADMIN TICKET ASSIGNMENT AND REASSIGNMENT API
# =====================================================

class AdminTicketAssignmentView(APIView):
    permission_classes = [IsAuthenticated, IsCompanyAdmin]

    @transaction.atomic
    def patch(self, request, company_id, ticket_id):
        ticket = Ticket.objects.select_for_update().filter(
            id=ticket_id,
            company_id=company_id,
            company__is_active=True,
        ).first()

        if ticket is None:
            return Response(
                {"error": "Ticket not found in this company."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TicketAssignmentSerializer(
            data=request.data,
            context={"company_id": company_id},
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        new_agent = serializer.validated_data["assigned_agent"]
        old_agent_id = ticket.assigned_agent_id

        if old_agent_id == new_agent.id:
            return Response({
                "message": "This ticket is already assigned to this agent.",
                "ticket": {
                    "id": ticket.id,
                    "ticket_number": ticket.ticket_number,
                    "status": ticket.status,
                    "previous_agent_id": old_agent_id,
                    "assigned_agent_id": new_agent.id,
                    "assigned_agent": new_agent.username,
                },
            }, status=status.HTTP_200_OK)

        ticket.assigned_agent = new_agent
        ticket.save(update_fields=[
            "assigned_agent",
            "updated_at",
        ])

        write_audit(
            company=ticket.company,
            actor=request.user,
            action="ticket.reassigned",
            resource_type="Ticket",
            resource_id=ticket.id,
            details={
                "previous_agent_id": old_agent_id,
                "assigned_agent_id": new_agent.id,
            },
            ip_address=request.META.get("REMOTE_ADDR"),
        )

        create_notification(
            company=ticket.company,
            recipient=new_agent,
            title="Ticket assigned",
            body=f"Ticket {ticket.ticket_number} has been assigned to you.",
            kind="ticket_assigned",
            ticket=ticket,
        )

        old_agent = User.objects.filter(pk=old_agent_id).first()
        if old_agent is not None and old_agent.id != new_agent.id:
            create_notification(
                company=ticket.company,
                recipient=old_agent,
                title="Ticket reassigned",
                body=(
                    f"Ticket {ticket.ticket_number} has been reassigned "
                    "to another agent."
                ),
                kind="ticket_reassigned",
                ticket=ticket,
            )

        message = "Ticket reassigned successfully."

        return Response({
            "message": message,
            "ticket": {
                "id": ticket.id,
                "ticket_number": ticket.ticket_number,
                "status": ticket.status,
                "previous_agent_id": old_agent_id,
                "assigned_agent_id": new_agent.id,
                "assigned_agent": new_agent.username,
            },
        }, status=status.HTTP_200_OK)


class AgentAssignedTicketListView(APIView):
    permission_classes = [IsAuthenticated, HasCompanyPermission]
    required_permission = "tickets.view"

    def get(self, request, company_id):
        membership = membership_for(request.user, company_id)
        if membership is None or membership.role.slug != "agent":
            return Response({"error": "Active agent membership is required."}, status=status.HTTP_403_FORBIDDEN)
        tickets = Ticket.objects.filter(
            company_id=company_id, company__is_active=True, assigned_agent=request.user,
        ).select_related("customer", "complaint__category").order_by("-created_at")
        return Response([{
            "id": item.id, "ticket_number": item.ticket_number,
            "subject": item.complaint.subject, "description": item.complaint.description,
            "category": item.complaint.category.name, "priority": item.priority,
            "status": item.status,
            "customer_name": f"{item.customer.first_name} {item.customer.last_name}".strip(),
            "created_at": item.created_at,
        } for item in tickets], status=status.HTTP_200_OK)


# =====================================================
# 19. AGENT TICKET STATUS UPDATE API
# =====================================================

class AgentTicketStatusUpdateView(APIView):
    permission_classes = [IsAuthenticated, HasCompanyPermission]
    required_permission = "tickets.update"

    @transaction.atomic
    def patch(self, request, company_id, ticket_id):
        membership = CompanyMembership.objects.filter(
            user=request.user,
            company_id=company_id,
            company__is_active=True,
            is_active=True,
            role__slug="agent",
        ).first()

        if membership is None:
            return Response(
                {"error": "Active agent membership is required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        ticket = Ticket.objects.select_for_update().filter(
            id=ticket_id,
            company_id=company_id,
            company__is_active=True,
            assigned_agent=request.user,
        ).first()

        if ticket is None:
            return Response(
                {"error": "Assigned ticket not found in this company."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TicketStatusUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            ticket = update_ticket_status(
                ticket=ticket,
                new_status=serializer.validated_data["status"],
                changed_by=request.user,
                note=serializer.validated_data.get("note", ""),
                allow_close=True,
            )

        except ValidationError as error:
            return Response(
                error.detail,
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response({
            "message": "Ticket status updated successfully.",
            "ticket_id": ticket.id,
            "ticket_number": ticket.ticket_number,
            "status": ticket.status,
        }, status=status.HTTP_200_OK)


# =====================================================
# 20. ADMIN TICKET STATUS UPDATE API
# =====================================================

class AdminTicketStatusUpdateView(APIView):
    permission_classes = [IsAuthenticated, IsCompanyAdmin]

    @transaction.atomic
    def patch(self, request, company_id, ticket_id):
        ticket = Ticket.objects.select_for_update().filter(
            id=ticket_id,
            company_id=company_id,
            company__is_active=True,
        ).first()

        if ticket is None:
            return Response(
                {"error": "Ticket not found in this company."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = TicketStatusUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            ticket = update_ticket_status(
                ticket=ticket,
                new_status=serializer.validated_data["status"],
                changed_by=request.user,
                note=serializer.validated_data.get("note", ""),
                allow_close=True,
            )

        except ValidationError as error:
            return Response(
                error.detail,
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response({
            "message": "Ticket status updated successfully.",
            "ticket_id": ticket.id,
            "ticket_number": ticket.ticket_number,
            "status": ticket.status,
        }, status=status.HTTP_200_OK)

# =====================================================
# 21. TICKET CONVERSATIONS AND ATTACHMENTS
# =====================================================

class TicketConversationView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_access(self, request, company_id, ticket_id):
        ticket = Ticket.objects.select_related(
            "customer",
            "assigned_agent",
        ).filter(
            id=ticket_id,
            company_id=company_id,
            company__is_active=True,
        ).first()

        if ticket is None:
            return None, False, False

        membership = CompanyMembership.objects.select_related("role").filter(
            user=request.user,
            company_id=company_id,
            is_active=True,
            company__is_active=True,
        ).first()

        if membership is None:
            return None, False, False

        role = membership.role.slug

        is_admin = role == "company_admin"

        is_agent = (
            role == "agent"
            and ticket.assigned_agent_id == request.user.id
        )

        is_customer = (
            role == "customer"
            and ticket.customer.email.lower()
            == (request.user.email or "").lower()
        )

        if not (is_admin or is_agent or is_customer):
            return None, False, False

        return ticket, is_customer, (is_admin or is_agent)

    def serialize_message(self, message, ticket, customer_user_id):
        receipts = list(message.read_receipts.all())

        if message.is_internal:
            # Internal notes are shared by support staff. A view by another
            # authorized staff member counts as a read.
            read_receipt = next(
                (
                    receipt for receipt in receipts
                    if receipt.reader_id != message.sender_id
                ),
                None,
            )
        else:
            # Public customer messages are read by the assigned agent;
            # public staff replies are read by the customer. An admin
            # opening the thread is not a substitute for either recipient.
            expected_reader_id = (
                ticket.assigned_agent_id
                if customer_user_id and message.sender_id == customer_user_id
                else customer_user_id
            )
            read_receipt = next(
                (
                    receipt for receipt in receipts
                    if expected_reader_id is not None
                    and receipt.reader_id == expected_reader_id
                ),
                None,
            )

        return {
            "id": message.id,
            "ticket_id": message.ticket_id,
            "sender": {
                "id": message.sender_id,
                "username": message.sender.username,
            },
            "message": message.message,
            "is_internal": message.is_internal,
            "created_at": message.created_at,
            "is_read": read_receipt is not None,
            "read_at": read_receipt.read_at if read_receipt else None,
            "attachments": [
                {
                    "id": item.id,
                    "name": item.original_name,
                    "content_type": item.content_type,
                    "size": item.size,
                    "url": (f"/api/companies/{ticket.company_id}/tickets/{ticket.id}/attachments/{item.id}/" if item.file else None),
                }
                for item in message.attachments.all()
            ],
        }

    def get(self, request, company_id, ticket_id):
        ticket, is_customer, staff = self.get_access(
            request,
            company_id,
            ticket_id,
        )

        if ticket is None:
            return Response(
                {"error": "Ticket not found or you do not have access."},
                status=status.HTTP_404_NOT_FOUND,
            )

        customer_user_id = User.objects.filter(
            email__iexact=ticket.customer.email,
            is_active=True,
        ).values_list("id", flat=True).first()

        messages = ticket.conversation_messages.select_related(
            "sender"
        ).prefetch_related(
            "attachments",
            "read_receipts",
        )

        # Customers must not see internal notes.
        if is_customer:
            messages = messages.filter(is_internal=False)

        # Opening the conversation is the read action. Store a receipt for
        # this exact reader; do not overwrite a global message timestamp.
        incoming_message_ids = messages.exclude(
            sender=request.user
        ).values_list("id", flat=True)

        for message_id in incoming_message_ids:
            MessageReadReceipt.objects.get_or_create(
                message_id=message_id,
                reader=request.user,
            )

        return Response(
            [
                self.serialize_message(item, ticket, customer_user_id)
                for item in messages
            ],
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def post(self, request, company_id, ticket_id):
        ticket, is_customer, staff = self.get_access(
            request,
            company_id,
            ticket_id,
        )

        if ticket is None:
            return Response(
                {"error": "Ticket not found or you do not have access."},
                status=status.HTTP_404_NOT_FOUND,
            )

        raw_message = request.data.get("message", "")
        if not isinstance(raw_message, str):
            return Response(
                {"message": ["Expected a text value."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        message_text = raw_message.strip()
        if not message_text:
            return Response(
                {"message": ["This field is required."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(message_text) > 10000:
            return Response(
                {"message": ["Message cannot exceed 10000 characters."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_is_internal = request.data.get("is_internal", False)
        if isinstance(raw_is_internal, bool):
            is_internal = raw_is_internal
        elif str(raw_is_internal).lower() in ("true", "1"):
            is_internal = True
        elif str(raw_is_internal).lower() in ("false", "0", ""):
            is_internal = False
        else:
            return Response(
                {"is_internal": ["Expected true or false."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if is_internal and not staff:
            return Response(
                {
                    "error": (
                        "Only assigned agents and company admins "
                        "can create internal notes."
                    )
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        files = request.FILES.getlist("attachments")

        if len(files) > 5:
            return Response(
                {
                    "error": (
                        "You can attach a maximum of 5 files per message."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        import os
        import mimetypes
        import zipfile

        allowed_extensions = {
            ".pdf",
            ".png",
            ".jpg",
            ".jpeg",
            ".txt",
            ".csv",
            ".doc",
            ".docx",
            ".xlsx",
        }

        for uploaded in files:
            if uploaded.size <= 0:
                return Response(
                    {"error": f"{uploaded.name} is empty."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if uploaded.size > 10 * 1024 * 1024:
                return Response(
                    {
                        "error": (
                            f"{uploaded.name} exceeds the 10 MB file limit."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            extension = os.path.splitext(uploaded.name)[1].lower()

            if extension not in allowed_extensions:
                return Response(
                    {
                        "error": (
                            f"File type {extension or 'unknown'} "
                            "is not allowed."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Validate file signatures rather than trusting the browser's
            # Content-Type header or the filename extension alone.
            header = uploaded.read(16)
            uploaded.seek(0)
            valid_signature = True

            if extension == ".pdf":
                valid_signature = header.startswith(b"%PDF-")
            elif extension == ".png":
                valid_signature = header.startswith(b"\x89PNG\r\n\x1a\n")
            elif extension in (".jpg", ".jpeg"):
                valid_signature = header.startswith(b"\xff\xd8\xff")
            elif extension in (".doc", ".xls"):
                valid_signature = header.startswith(
                    b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
                )
            elif extension in (".docx", ".xlsx"):
                try:
                    with zipfile.ZipFile(uploaded) as archive:
                        names = set(archive.namelist())
                    required_member = (
                        "word/document.xml"
                        if extension == ".docx"
                        else "xl/workbook.xml"
                    )
                    valid_signature = required_member in names
                except (zipfile.BadZipFile, OSError):
                    valid_signature = False
                finally:
                    uploaded.seek(0)
            elif extension in (".txt", ".csv"):
                sample = uploaded.read(8192)
                uploaded.seek(0)
                valid_signature = b"\x00" not in sample

            if not valid_signature:
                return Response(
                    {
                        "error": (
                            f"{uploaded.name} does not match its "
                            "declared file type."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        message = ConversationMessage.objects.create(
            company_id=company_id,
            ticket=ticket,
            sender=request.user,
            message=message_text,
            is_internal=is_internal,
        )

        for uploaded in files:
            ConversationAttachment.objects.create(
                company_id=company_id,
                message=message,
                file=uploaded,
                original_name=uploaded.name[:255],
                content_type=(
                    mimetypes.guess_type(uploaded.name)[0]
                    or "application/octet-stream"
                )[:120],
                size=uploaded.size,
            )

        if not is_internal:
            if staff:
                notify_ticket_customer(
                    ticket,
                    "New reply on your ticket",
                    f"An agent replied to ticket {ticket.ticket_number}.",
                    "ticket_message",
                )
            else:
                create_notification(
                    company=ticket.company,
                    recipient=ticket.assigned_agent,
                    title="New customer reply",
                    body=(
                        f"The customer replied to ticket "
                        f"{ticket.ticket_number}."
                    ),
                    kind="ticket_message",
                    ticket=ticket,
                )

        write_audit(
            company=ticket.company,
            actor=request.user,
            action=(
                "ticket.internal_note_added"
                if is_internal
                else "ticket.message_added"
            ),
            resource_type="ConversationMessage",
            resource_id=message.id,
            details={
                "ticket_id": ticket.id,
                "attachment_count": len(files),
            },
            ip_address=request.META.get("REMOTE_ADDR"),
        )

        # Only a customer-visible staff reply satisfies first response.
        # Internal notes must not stop the customer's response clock.
        if (
            staff
            and not is_internal
            and hasattr(ticket, "sla")
            and ticket.sla.first_responded_at is None
        ):
            ticket.sla.first_responded_at = timezone.now()
            ticket.sla.save(update_fields=["first_responded_at"])

        customer_user_id = User.objects.filter(
            email__iexact=ticket.customer.email,
            is_active=True,
        ).values_list("id", flat=True).first()

        message = ConversationMessage.objects.select_related(
            "sender"
        ).prefetch_related(
            "attachments",
            "read_receipts",
        ).get(pk=message.pk)

        return Response(
            {
                "message": "Conversation message created successfully.",
                "data": self.serialize_message(
                    message, ticket, customer_user_id
                ),
            },
            status=status.HTTP_201_CREATED,
        )


class TicketAttachmentDownloadView(APIView):
    """Stream ticket attachments only to authorized conversation participants."""

    permission_classes = [IsAuthenticated]

    def get(self, request, company_id, ticket_id, attachment_id):
        ticket, is_customer, _staff = TicketConversationView().get_access(
            request,
            company_id,
            ticket_id,
        )
        if ticket is None:
            return Response(
                {"error": "Attachment not found or you do not have access."},
                status=status.HTTP_404_NOT_FOUND,
            )

        attachment = ConversationAttachment.objects.select_related(
            "message"
        ).filter(
            id=attachment_id,
            company_id=company_id,
            message__ticket=ticket,
        ).first()

        if attachment is None or (
            is_customer and attachment.message.is_internal
        ):
            return Response(
                {"error": "Attachment not found or you do not have access."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            file_handle = attachment.file.open("rb")
        except (FileNotFoundError, OSError, ValueError):
            return Response(
                {"error": "The requested attachment is unavailable."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return FileResponse(
            file_handle,
            as_attachment=True,
            filename=attachment.original_name,
            content_type=(
                attachment.content_type or "application/octet-stream"
            ),
        )


# =====================================================
# 22. FAQ API
# =====================================================

class FAQView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_id):
        if not membership_for(request.user, company_id):
            return Response(
                {"error": "Active company membership required."},
                status=403,
            )

        qs = FAQArticle.objects.filter(
            company_id=company_id,
            is_published=True,
            category__is_active=True,
            category__company_id=company_id,
        ).select_related("category")

        return Response([
            {
                "id": x.id,
                "category": x.category.name,
                "question": x.question,
                "answer": x.answer,
                "link": x.link,
            }
            for x in qs
        ])

    @transaction.atomic
    def post(self, request, company_id):
        if not admin_required(request.user, company_id):
            return Response(
                {"error": "Company administrator access required."},
                status=403,
            )

        raw_question = request.data.get("question", "")
        raw_answer = request.data.get("answer", "")
        if not isinstance(raw_question, str) or not isinstance(raw_answer, str):
            return Response(
                {"error": "Question and answer must be text values."},
                status=400,
            )

        question = raw_question.strip()
        answer = raw_answer.strip()
        category_id = request.data.get("category")

        if not question or len(question) > 255 or not answer:
            return Response(
                {"error": "Provide a question (up to 255 characters) and an answer."},
                status=400,
            )

        if isinstance(category_id, bool):
            category_id = None
        else:
            try:
                category_id = int(category_id)
            except (TypeError, ValueError):
                category_id = None

        category = FAQCategory.objects.filter(
            id=category_id,
            company_id=company_id,
            is_active=True,
        ).first()

        if not question or not answer or not category:
            return Response(
                {
                    "error": (
                        "question, answer and a valid category are required."
                    )
                },
                status=400,
            )

        is_published = request.data.get("is_published", False)
        if not isinstance(is_published, bool):
            return Response(
                {"is_published": ["Expected true or false."]},
                status=400,
            )

        link = str(request.data.get("link", "")).strip()
        if link:
            from django.core.validators import URLValidator
            from django.core.exceptions import ValidationError as DjangoValidationError

            try:
                URLValidator(schemes=["http", "https"])(link)
            except DjangoValidationError:
                return Response(
                    {"link": ["Enter a valid HTTP or HTTPS URL."]},
                    status=400,
                )

        article = FAQArticle.objects.create(
            company_id=company_id,
            category=category,
            question=question,
            answer=answer,
            link=link,
            is_published=is_published,
            created_by=request.user,
        )

        audit(
            company_id,
            request.user,
            "faq.created",
            "FAQArticle",
            article.id,
            request=request,
        )

        return Response({
            "id": article.id,
            "question": article.question,
            "answer": article.answer,
            "link": article.link,
            "is_published": article.is_published,
        }, status=201)


# =====================================================
# BULK FAQ CREATION API
# =====================================================

class BulkFAQView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, company_id):
        if not admin_required(request.user, company_id):
            return Response(
                {"error": "Company administrator access required."},
                status=403,
            )

        faqs = request.data.get("faqs")

        if not isinstance(faqs, list) or not faqs:
            return Response(
                {"error": "Provide a non-empty faqs list."},
                status=400,
            )

        if len(faqs) > 100:
            return Response(
                {"error": "Maximum 100 FAQs per request."},
                status=400,
            )

        validated_faqs = []

        for index, item in enumerate(faqs):
            if not isinstance(item, dict):
                return Response(
                    {"error": f"FAQ at index {index} must be an object."},
                    status=400,
                )

            question = str(item.get("question", "")).strip()
            answer = str(item.get("answer", "")).strip()
            category_id = item.get("category")
            if isinstance(category_id, bool):
                category_id = None
            else:
                try:
                    category_id = int(category_id)
                except (TypeError, ValueError):
                    category_id = None

            if not question or len(question) > 255 or not answer:
                return Response(
                    {"error": f"FAQ at index {index} has invalid question or answer text."},
                    status=400,
                )

            category = FAQCategory.objects.filter(
                id=category_id,
                company_id=company_id,
                is_active=True,
            ).first()

            if not question or not answer or not category:
                return Response(
                    {
                        "error": (
                            f"FAQ at index {index} requires a question, "
                            "answer and valid category."
                        )
                    },
                    status=400,
                )

            link = str(item.get("link", "")).strip()

            if link:
                if len(link) > 500:
                    return Response(
                        {"error": f"URL at FAQ index {index} is too long."},
                        status=400,
                    )
                from django.core.validators import URLValidator
                from django.core.exceptions import ValidationError

                try:
                    URLValidator(schemes=["http", "https"])(link)
                except ValidationError:
                    return Response(
                        {"error": f"Invalid URL at FAQ index {index}."},
                        status=400,
                    )

            is_published = item.get("is_published", False)

            if not isinstance(is_published, bool):
                return Response(
                    {"error": f"is_published must be true or false at index {index}."},
                    status=400,
                )

            validated_faqs.append({
                "category": category,
                "question": question,
                "answer": answer,
                "link": link,
                "is_published": is_published,
            })

        from django.db import transaction

        with transaction.atomic():
            articles = FAQArticle.objects.bulk_create([
                FAQArticle(
                    company_id=company_id,
                    category=item["category"],
                    question=item["question"],
                    answer=item["answer"],
                    link=item["link"],
                    is_published=item["is_published"],
                    created_by=request.user,
                )
                for item in validated_faqs
            ])

            for article in articles:
                audit(
                    company_id,
                    request.user,
                    "faq.created",
                    "FAQArticle",
                    article.id,
                    request=request,
                )

        return Response(
            {
                "message": f"{len(articles)} FAQs created successfully.",
                "count": len(articles),
                "faqs": [
                    {
                        "id": article.id,
                        "question": article.question,
                        "answer": article.answer,
                        "link": article.link,
                        "is_published": article.is_published,
                    }
                    for article in articles
                ],
            },
            status=201,
        )

# =====================================================
# 23. FAQ CATEGORY API
# =====================================================

class FAQCategoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_id):
        if not membership_for(request.user, company_id):
            return Response(
                {"error": "Active company membership required."},
                status=403,
            )

        categories = FAQCategory.objects.filter(
            company_id=company_id,
        )
        if not admin_required(request.user, company_id):
            categories = categories.filter(is_active=True)

        return Response(
            list(
                categories.values(
                    "id",
                    "name",
                    "description",
                    "is_active",
                )
            )
        )

    @transaction.atomic
    def post(self, request, company_id):
        if not admin_required(request.user, company_id):
            return Response(
                {"error": "Company administrator access required."},
                status=403,
            )

        raw_name = request.data.get("name", "")
        description = request.data.get("description", "")
        if not isinstance(raw_name, str) or not isinstance(description, str):
            return Response(
                {"error": "Category name and description must be text."},
                status=400,
            )

        name = raw_name.strip()
        if not name or len(name) > 120:
            return Response(
                {"name": ["Provide a name of at most 120 characters."]},
                status=400,
            )

        obj, created = FAQCategory.objects.get_or_create(
            company_id=company_id,
            name=name,
            defaults={
                "description": description.strip(),
            },
        )

        if not created:
            return Response(
                {"name": ["This category already exists."]},
                status=400,
            )

        audit(
            company_id,
            request.user,
            "faq_category.created",
            "FAQCategory",
            obj.id,
            {"name": obj.name},
            request,
        )

        return Response(
            {"id": obj.id, "name": obj.name},
            status=201,
        )


# =====================================================
# 24. SLA POLICY API
# =====================================================

class SLAPolicyView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_id):
        if not admin_required(request.user, company_id):
            return Response(
                {"error": "Company administrator access required."},
                status=403,
            )

        return Response(
            list(
                SLAPolicy.objects.filter(
                    company_id=company_id
                ).values()
            )
        )

    @transaction.atomic
    def post(self, request, company_id):
        if not admin_required(request.user, company_id):
            return Response(
                {"error": "Company administrator access required."},
                status=403,
            )

        name = request.data.get("name")
        priority = request.data.get("priority", "medium")
        is_active = request.data.get("is_active", True)

        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 120:
            return Response(
                {"name": ["Provide a name of at most 120 characters."]},
                status=400,
            )

        if not isinstance(priority, str) or priority not in {"low", "medium", "high", "urgent"}:
            return Response(
                {"priority": ["Choose low, medium, high or urgent."]},
                status=400,
            )

        if not isinstance(is_active, bool):
            return Response(
                {"is_active": ["Expected true or false."]},
                status=400,
            )

        raw_first_response = request.data.get("first_response_minutes", 240)
        raw_resolution = request.data.get("resolution_minutes", 1440)

        try:
            if (
                isinstance(raw_first_response, bool)
                or isinstance(raw_resolution, bool)
                or not str(raw_first_response).isdigit()
                or not str(raw_resolution).isdigit()
            ):
                raise ValueError

            first_response_minutes = int(raw_first_response)
            resolution_minutes = int(raw_resolution)
        except (TypeError, ValueError):
            return Response(
                {"error": "SLA minute values must be positive integers."},
                status=400,
            )

        if first_response_minutes <= 0 or resolution_minutes <= 0:
            return Response(
                {"error": "SLA minute values must be positive integers."},
                status=400,
            )

        if SLAPolicy.objects.filter(
            company_id=company_id,
            name__iexact=name.strip(),
        ).exists():
            return Response(
                {"name": ["An SLA policy with this name already exists."]},
                status=409,
            )

        obj = SLAPolicy.objects.create(
            company_id=company_id,
            name=name.strip(),
            priority=priority,
            first_response_minutes=first_response_minutes,
            resolution_minutes=resolution_minutes,
            is_active=is_active,
        )

        audit(
            company_id,
            request.user,
            "sla_policy.created",
            "SLAPolicy",
            obj.id,
            request=request,
        )

        return Response({
            "id": obj.id,
            "name": obj.name,
            "priority": obj.priority,
            "first_response_minutes": obj.first_response_minutes,
            "resolution_minutes": obj.resolution_minutes,
        }, status=201)


# =====================================================
# 25. NOTIFICATION LIST API
# =====================================================

class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_id):
        if not membership_for(request.user, company_id):
            return Response(
                {"error": "Active company membership required."},
                status=403,
            )

        qs = Notification.objects.filter(
            company_id=company_id,
            recipient=request.user,
        )

        return Response(
            list(
                qs.values(
                    "id",
                    "title",
                    "body",
                    "kind",
                    "ticket_id",
                    "is_read",
                    "created_at",
                )
            )
        )

    def patch(self, request, company_id):
        if not membership_for(request.user, company_id):
            return Response(
                {"error": "Active company membership required."},
                status=403,
            )

        ids = request.data.get("ids")

        qs = Notification.objects.filter(
            company_id=company_id,
            recipient=request.user,
        )

        if ids is not None:
            if not isinstance(ids, list):
                return Response(
                    {"ids": ["Expected a list of notification IDs."]},
                    status=400,
                )

            if any(
                isinstance(item, bool)
                or not str(item).isdigit()
                or int(item) <= 0
                for item in ids
            ):
                return Response(
                    {"ids": ["Every notification ID must be a positive integer."]},
                    status=400,
                )

            qs = qs.filter(id__in=[int(item) for item in ids])

        updated = qs.update(
            is_read=True,
            read_at=timezone.now(),
        )

        return Response({
            "message": "Notifications marked as read.",
            "updated": updated,
        })

# =====================================================
# 29. TICKET FEEDBACK API
# =====================================================

class TicketFeedbackView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, company_id, ticket_id):
        member = membership_for(request.user, company_id)

        if not member or member.role.slug != "customer":
            return Response(
                {"error": "Active customer membership required."},
                status=403,
            )

        ticket = Ticket.objects.select_for_update().select_related(
            "customer"
        ).filter(
            id=ticket_id,
            company_id=company_id,
            customer__email__iexact=request.user.email,
            status__in=("resolved", "closed"),
        ).first()

        if not ticket:
            return Response(
                {
                    "error": (
                        "Only your resolved or closed tickets can be rated."
                    )
                },
                status=404,
            )

        raw_rating = request.data.get("rating")
        if (
            isinstance(raw_rating, bool)
            or not str(raw_rating).isdigit()
        ):
            return Response(
                {"rating": ["Provide an integer from 1 to 5."]},
                status=400,
            )

        rating = int(raw_rating)
        if rating < 1 or rating > 5:
            return Response(
                {"rating": ["Rating must be between 1 and 5."]},
                status=400,
            )

        comment = request.data.get("comment", "")
        if not isinstance(comment, str) or len(comment) > 5000:
            return Response(
                {"comment": ["Comment must be text up to 5000 characters."]},
                status=400,
            )

        obj, created = TicketFeedback.objects.get_or_create(
            ticket=ticket,
            defaults={
                "company_id": company_id,
                "customer": ticket.customer,
                "rating": rating,
                "comment": comment.strip(),
            },
        )

        if not created:
            return Response(
                {
                    "error": (
                        "Feedback has already been submitted "
                        "for this ticket."
                    )
                },
                status=409,
            )

        audit(
            company_id,
            request.user,
            "ticket.feedback_submitted",
            "TicketFeedback",
            obj.id,
            {"rating": rating},
            request,
        )

        return Response({
            "id": obj.id,
            "rating": obj.rating,
            "comment": obj.comment,
        }, status=201)


# =====================================================
# 30. COMPANY REPORTS API
# =====================================================

class CompanyReportsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_id):
        if not admin_required(request.user, company_id):
            return Response(
                {"error": "Company administrator access required."},
                status=403,
            )

        tickets = Ticket.objects.filter(company_id=company_id)

        return Response({
            "tickets": {
                "total": tickets.count(),
                "by_status": list(
                    tickets.values("status").annotate(
                        count=Count("id")
                    ).order_by("status")
                ),
                "by_priority": list(
                    tickets.values("priority").annotate(
                        count=Count("id")
                    ).order_by("priority")
                ),
                "by_category": list(
                    tickets.values(
                        "complaint__category__name"
                    ).annotate(
                        count=Count("id")
                    ).order_by("-count")
                ),
            },
            "customers": Customer.objects.filter(
                company_id=company_id
            ).count(),
            "feedback": {
                "count": TicketFeedback.objects.filter(
                    company_id=company_id
                ).count(),
                "average_rating": (
                    TicketFeedback.objects.filter(
                        company_id=company_id
                    ).aggregate(
                        value=Avg("rating")
                    )["value"]
                ),
            },
            "sla": {
                "tracked_tickets": TicketSLA.objects.filter(
                    ticket__company_id=company_id
                ).count(),
                "overdue_first_responses": TicketSLA.objects.filter(
                    ticket__company_id=company_id,
                    ticket__status__in=("open", "in_progress"),
                    first_responded_at__isnull=True,
                    response_due_at__lt=timezone.now(),
                ).count(),
                "overdue_resolutions": TicketSLA.objects.filter(
                    ticket__company_id=company_id,
                    ticket__status__in=("open", "in_progress"),
                    resolved_at__isnull=True,
                    resolution_due_at__lt=timezone.now(),
                ).count(),
                "breached_first_responses": TicketSLA.objects.filter(
                    ticket__company_id=company_id,
                    first_response_breached_at__isnull=False,
                ).count(),
                "breached_resolutions": TicketSLA.objects.filter(
                    ticket__company_id=company_id,
                    resolution_breached_at__isnull=False,
                ).count(),
            },
        })


# =====================================================
# 31. AUDIT LOG API
# =====================================================

class AuditLogView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_id):
        if not admin_required(request.user, company_id):
            return Response(
                {"error": "Company administrator access required."},
                status=403,
            )

        qs = AuditLog.objects.filter(
            company_id=company_id
        ).select_related("actor")

        action = request.query_params.get("action")

        if action:
            qs = qs.filter(action=action)

        return Response([
            {
                "id": x.id,
                "actor": x.actor.username if x.actor else None,
                "action": x.action,
                "resource_type": x.resource_type,
                "resource_id": x.resource_id,
                "details": x.details,
                "ip_address": x.ip_address,
                "created_at": x.created_at,
            }
            for x in qs[:500]
        ])


# =====================================================
# 32. COMPANY SETTINGS API
# =====================================================

class CompanySettingsView(APIView):
    permission_classes = [IsAuthenticated]

    ALLOWED_KEYS = {
        "company_profile",
        "business_hours",
        "notification_preferences",
        "ticket_preferences",
    }

    def get(self, request, company_id):
        if not membership_for(request.user, company_id):
            return Response(
                {"error": "Active company membership required."},
                status=403,
            )

        return Response({
            x.key: x.value
            for x in CompanySetting.objects.filter(
                company_id=company_id
            )
        })

    @transaction.atomic
    def patch(self, request, company_id):
        if not admin_required(request.user, company_id):
            return Response(
                {"error": "Company administrator access required."},
                status=403,
            )

        if not isinstance(request.data, dict) or not request.data:
            return Response(
                {
                    "error": (
                        "Provide a non-empty JSON object of settings."
                    )
                },
                status=400,
            )

        invalid = set(request.data.keys()) - self.ALLOWED_KEYS

        if invalid:
            return Response(
                {
                    "error": "Unsupported setting keys.",
                    "invalid_keys": sorted(invalid),
                },
                status=400,
            )

        for key, value in request.data.items():
            obj, _ = CompanySetting.objects.update_or_create(
                company_id=company_id,
                key=key,
                defaults={
                    "value": value,
                    "updated_by": request.user,
                },
            )

            audit(
                company_id,
                request.user,
                "company_setting.updated",
                "CompanySetting",
                obj.id,
                {"key": key},
                request,
            )

        return Response({
            "message": "Company settings updated.",
            "settings": {
                x.key: x.value
                for x in CompanySetting.objects.filter(
                    company_id=company_id
                )
            },
        })

# =====================================================
# 33. AI SUPPORT API
# =====================================================

class AISupportView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_support"

    def post(self, request, company_id):
        # Verify that the logged-in user is an active customer
        membership = CompanyMembership.objects.filter(
            user=request.user,
            company_id=company_id,
            company__is_active=True,
            is_active=True,
            role__slug="customer",
        ).select_related("company").first()

        if membership is None:
            return Response(
                {
                    "error": "Active customer membership is required."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        # Get the customer's question
        raw_question = request.data.get("question", "")
        if not isinstance(raw_question, str):
            return Response(
                {"question": ["Expected a text value."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        question = raw_question.strip()

        if not question:
            return Response(
                {"error": "Please enter your question."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(question) > 4000:
            return Response(
                {"error": "Question cannot exceed 4000 characters."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Retrieve FAQs belonging only to this company
        faq_context = get_company_faq_context(company_id)

        # Generate an AI response using Gemini
        try:
            answer = generate_ai_response(
                question=question,
                faq_context=faq_context,
            )

        except GeminiServiceError:
            return Response(
                {
                    "error": (
                        "AI Support is temporarily unavailable. "
                        "Please try again later."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            {
                "company_id": company_id,
                "question": question,
                "answer": answer,
                "source": "Gemini AI with company FAQ context",
            },
            status=status.HTTP_200_OK,
        )
