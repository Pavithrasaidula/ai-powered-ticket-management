from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from api.models import (
    CompanyMembership,
    LiveChatSession,
    LiveChatMessage,
    LiveChatMessageReadReceipt,
    Notification,
)
from api.services.platform_service import write_audit


def _membership_for(user, company_id):
    return CompanyMembership.objects.select_related(
        "company",
        "role",
    ).filter(
        user=user,
        company_id=company_id,
        company__is_active=True,
        is_active=True,
    ).first()


def _session_access(user, company_id, session_id):
    session = LiveChatSession.objects.select_related(
        "company",
        "customer",
        "assigned_agent",
    ).filter(
        pk=session_id,
        company_id=company_id,
        company__is_active=True,
    ).first()
    if session is None:
        return None, None

    membership = _membership_for(user, company_id)
    if membership is None:
        return None, None

    role = membership.role.slug
    if role == "customer" and session.customer_id == user.id:
        return session, role
    if role == "company_admin":
        return session, role
    if role == "agent" and (
        session.assigned_agent_id == user.id
        or session.status == "waiting"
    ):
        return session, role

    return None, None


def _session_payload(session):
    return {
        "id": session.id,
        "company_id": session.company_id,
        "customer": {
            "id": session.customer_id,
            "username": session.customer.username,
        },
        "assigned_agent": (
            {
                "id": session.assigned_agent_id,
                "username": session.assigned_agent.username,
            }
            if session.assigned_agent_id else None
        ),
        "subject": session.subject,
        "status": session.status,
        "started_at": session.started_at,
        "ended_at": session.ended_at,
    }


def _message_payload(message, session):
    receipts = list(message.read_receipts.all())

    if message.sender_id == session.customer_id:
        if session.assigned_agent_id:
            receipt = next(
                (
                    item for item in receipts
                    if item.reader_id == session.assigned_agent_id
                ),
                None,
            )
        else:
            # While waiting for an agent, any active company support agent
            # can pick up the session and count as the first reader.
            staff_reader_ids = set(
                CompanyMembership.objects.filter(
                    company_id=session.company_id,
                    is_active=True,
                    role__slug__in=("agent", "company_admin"),
                ).values_list("user_id", flat=True)
            )
            receipt = next(
                (
                    item for item in receipts
                    if item.reader_id in staff_reader_ids
                ),
                None,
            )
    else:
        receipt = next(
            (
                item for item in receipts
                if item.reader_id == session.customer_id
            ),
            None,
        )

    return {
        "id": message.id,
        "session_id": message.session_id,
        "sender": {
            "id": message.sender_id,
            "username": message.sender.username,
        },
        "message": message.message,
        "created_at": message.created_at,
        "is_read": receipt is not None,
        "read_at": receipt.read_at if receipt else None,
    }


class LiveChatSessionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_id):
        membership = _membership_for(request.user, company_id)
        if membership is None:
            return Response(
                {"error": "You are not an active member of this company."},
                status=status.HTTP_403_FORBIDDEN,
            )

        sessions = LiveChatSession.objects.filter(
            company_id=company_id,
        ).select_related(
            "customer",
            "assigned_agent",
        )

        if membership.role.slug == "customer":
            sessions = sessions.filter(customer=request.user)
        elif membership.role.slug == "agent":
            sessions = sessions.filter(
                Q(status="waiting")
                | Q(assigned_agent=request.user)
            )
        elif membership.role.slug != "company_admin":
            return Response(
                {"error": "You cannot view live chat sessions."},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response(
            [_session_payload(item) for item in sessions],
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def post(self, request, company_id):
        membership = CompanyMembership.objects.select_for_update().select_related(
            "company",
            "role",
        ).filter(
            user=request.user,
            company_id=company_id,
            company__is_active=True,
            is_active=True,
        ).first()
        if membership is None or membership.role.slug != "customer":
            return Response(
                {"error": "Only active company customers can start a live chat."},
                status=status.HTTP_403_FORBIDDEN,
            )

        subject = request.data.get("subject", "")
        if not isinstance(subject, str) or len(subject.strip()) > 200:
            return Response(
                {"subject": ["Provide a subject of at most 200 characters."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        existing = LiveChatSession.objects.filter(
            company_id=company_id,
            customer=request.user,
            status__in=("waiting", "active"),
        ).first()
        if existing:
            return Response(
                {
                    "error": "You already have an active live chat session.",
                    "session": _session_payload(existing),
                },
                status=status.HTTP_409_CONFLICT,
            )

        session = LiveChatSession.objects.create(
            company=membership.company,
            customer=request.user,
            subject=subject.strip(),
        )

        staff_memberships = CompanyMembership.objects.filter(
            company_id=company_id,
            is_active=True,
            role__slug__in=("agent", "company_admin"),
        ).select_related("user")

        for staff_membership in staff_memberships:
            Notification.objects.create(
                company=membership.company,
                recipient=staff_membership.user,
                title="New live chat request",
                body=(
                    f"{request.user.username} is waiting for support: "
                    f"{session.subject or 'No subject'}."
                ),
                kind="live_chat_started",
            )

        write_audit(
            company=membership.company,
            actor=request.user,
            action="live_chat.started",
            resource_type="LiveChatSession",
            resource_id=session.id,
            details={"subject": session.subject},
            ip_address=request.META.get("REMOTE_ADDR"),
        )

        return Response(
            {
                "message": "Live chat session started. Waiting for an agent.",
                "session": _session_payload(session),
            },
            status=status.HTTP_201_CREATED,
        )


class LiveChatSessionAcceptView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def patch(self, request, company_id, session_id):
        membership = _membership_for(request.user, company_id)
        if membership is None or membership.role.slug not in (
            "agent",
            "company_admin",
        ):
            return Response(
                {"error": "Only support staff can accept a live chat."},
                status=status.HTTP_403_FORBIDDEN,
            )

        session = LiveChatSession.objects.select_for_update().filter(
            pk=session_id,
            company_id=company_id,
            company__is_active=True,
        ).select_related("company", "customer", "assigned_agent").first()

        if session is None:
            return Response(
                {"error": "Live chat session not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if session.status == "active" and session.assigned_agent_id == request.user.id:
            return Response(
                {
                    "message": "You have already accepted this live chat.",
                    "session": _session_payload(session),
                },
                status=status.HTTP_200_OK,
            )

        if session.status != "waiting" or session.assigned_agent_id is not None:
            return Response(
                {"error": "This live chat is no longer waiting for an agent."},
                status=status.HTTP_409_CONFLICT,
            )

        session.assigned_agent = request.user
        session.status = "active"
        session.save(update_fields=[
            "assigned_agent",
            "status",
            "updated_at",
        ])

        Notification.objects.create(
            company=session.company,
            recipient=session.customer,
            title="Support agent joined your chat",
            body=f"{request.user.username} has joined your live chat.",
            kind="live_chat_accepted",
        )
        write_audit(
            company=session.company,
            actor=request.user,
            action="live_chat.accepted",
            resource_type="LiveChatSession",
            resource_id=session.id,
            details={},
            ip_address=request.META.get("REMOTE_ADDR"),
        )

        return Response(
            {
                "message": "Live chat accepted successfully.",
                "session": _session_payload(session),
            },
            status=status.HTTP_200_OK,
        )


class LiveChatMessagesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, company_id, session_id):
        session, role = _session_access(
            request.user,
            company_id,
            session_id,
        )
        if session is None:
            return Response(
                {"error": "Live chat session not found or access denied."},
                status=status.HTTP_404_NOT_FOUND,
            )

        messages = session.messages.select_related(
            "sender"
        ).prefetch_related("read_receipts")

        incoming_ids = messages.exclude(
            sender=request.user
        ).values_list("id", flat=True)
        for message_id in incoming_ids:
            LiveChatMessageReadReceipt.objects.get_or_create(
                message_id=message_id,
                reader=request.user,
            )

        messages = session.messages.select_related(
            "sender"
        ).prefetch_related("read_receipts")

        return Response(
            [_message_payload(item, session) for item in messages],
            status=status.HTTP_200_OK,
        )

    @transaction.atomic
    def post(self, request, company_id, session_id):
        session, role = _session_access(
            request.user,
            company_id,
            session_id,
        )
        if session is None:
            return Response(
                {"error": "Live chat session not found or access denied."},
                status=status.HTTP_404_NOT_FOUND,
            )

        session = LiveChatSession.objects.select_for_update().select_related(
            "company",
            "customer",
            "assigned_agent",
        ).get(pk=session.pk)

        if session.status == "ended":
            return Response(
                {"error": "This live chat session has ended."},
                status=status.HTTP_409_CONFLICT,
            )

        if role == "agent" and session.assigned_agent_id != request.user.id:
            return Response(
                {"error": "Accept this live chat before sending a message."},
                status=status.HTTP_403_FORBIDDEN,
            )

        raw_message = request.data.get("message", "")
        if not isinstance(raw_message, str) or not raw_message.strip():
            return Response(
                {"message": ["A non-empty text message is required."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        message_text = raw_message.strip()
        if len(message_text) > 10000:
            return Response(
                {"message": ["Message cannot exceed 10000 characters."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        message = LiveChatMessage.objects.create(
            session=session,
            sender=request.user,
            message=message_text,
        )

        if role == "customer":
            if session.assigned_agent_id:
                recipients = [session.assigned_agent]
            else:
                recipients = list(
                    CompanyMembership.objects.filter(
                        company_id=company_id,
                        is_active=True,
                        role__slug__in=("agent", "company_admin"),
                    ).select_related("user").values_list("user", flat=True)
                )
                from django.contrib.auth import get_user_model
                User = get_user_model()
                recipients = list(User.objects.filter(id__in=recipients))

            for recipient in recipients:
                Notification.objects.create(
                    company=session.company,
                    recipient=recipient,
                    title="New live chat message",
                    body=f"{request.user.username} sent a live chat message.",
                    kind="live_chat_message",
                )
        else:
            Notification.objects.create(
                company=session.company,
                recipient=session.customer,
                title="New live chat message",
                body=f"{request.user.username} sent you a live chat message.",
                kind="live_chat_message",
            )

        write_audit(
            company=session.company,
            actor=request.user,
            action="live_chat.message_sent",
            resource_type="LiveChatMessage",
            resource_id=message.id,
            details={"session_id": session.id},
            ip_address=request.META.get("REMOTE_ADDR"),
        )

        message = LiveChatMessage.objects.select_related(
            "sender"
        ).prefetch_related("read_receipts").get(pk=message.pk)

        return Response(
            {
                "message": "Live chat message sent.",
                "data": _message_payload(message, session),
            },
            status=status.HTTP_201_CREATED,
        )


class LiveChatSessionEndView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def patch(self, request, company_id, session_id):
        session, role = _session_access(
            request.user,
            company_id,
            session_id,
        )
        if session is None:
            return Response(
                {"error": "Live chat session not found or access denied."},
                status=status.HTTP_404_NOT_FOUND,
            )

        session = LiveChatSession.objects.select_for_update().select_related(
            "company",
            "customer",
            "assigned_agent",
        ).get(pk=session.pk)

        if role == "agent" and session.assigned_agent_id != request.user.id:
            return Response(
                {"error": "Only the assigned agent can end this live chat."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if session.status == "ended":
            return Response(
                {
                    "message": "Live chat session is already ended.",
                    "session": _session_payload(session),
                },
                status=status.HTTP_200_OK,
            )

        session.status = "ended"
        session.ended_at = timezone.now()
        session.save(update_fields=["status", "ended_at", "updated_at"])

        if role == "customer":
            if session.assigned_agent_id:
                recipients = [session.assigned_agent]
            else:
                recipients = [
                    item.user
                    for item in CompanyMembership.objects.filter(
                        company_id=company_id,
                        is_active=True,
                        role__slug__in=("agent", "company_admin"),
                    ).select_related("user")
                ]
        else:
            recipients = [session.customer]

        for recipient in recipients:
            Notification.objects.create(
                company=session.company,
                recipient=recipient,
                title="Live chat ended",
                body=f"Live chat session #{session.id} has ended.",
                kind="live_chat_ended",
            )

        write_audit(
            company=session.company,
            actor=request.user,
            action="live_chat.ended",
            resource_type="LiveChatSession",
            resource_id=session.id,
            details={"status": session.status},
            ip_address=request.META.get("REMOTE_ADDR"),
        )

        return Response(
            {
                "message": "Live chat session ended successfully.",
                "session": _session_payload(session),
            },
            status=status.HTTP_200_OK,
        )
