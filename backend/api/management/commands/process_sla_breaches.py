from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from api.models import (
    CompanyMembership,
    Notification,
    TicketSLA,
)
from api.services.platform_service import write_audit


class Command(BaseCommand):
    help = (
        "Process overdue ticket SLA deadlines and create one-time "
        "notifications for the assigned agent and company managers."
    )

    def handle(self, *args, **options):
        now = timezone.now()
        processed = 0

        overdue_slas = TicketSLA.objects.filter(
            ticket__status__in=("open", "in_progress"),
        ).select_related(
            "ticket",
            "ticket__company",
            "ticket__assigned_agent",
        ).order_by("id")

        for sla_id in overdue_slas.values_list("id", flat=True).iterator():
            with transaction.atomic():
                sla = (
                    TicketSLA.objects.select_for_update()
                    .select_related(
                        "ticket",
                        "ticket__company",
                        "ticket__assigned_agent",
                    )
                    .filter(pk=sla_id)
                    .first()
                )
                if sla is None:
                    continue

                ticket = sla.ticket
                if ticket.status not in ("open", "in_progress"):
                    continue

                breach_events = []

                if (
                    sla.first_responded_at is None
                    and sla.first_response_due_at < now
                    and sla.first_response_breached_at is None
                ):
                    sla.first_response_breached_at = now
                    breach_events.append((
                        "sla.first_response_breached",
                        "First response SLA breached",
                        (
                            f"Ticket {ticket.ticket_number} has not received "
                            "a public staff response before its first-response "
                            f"deadline ({sla.response_due_at.isoformat()})."
                        ),
                    ))

                if (
                    sla.resolved_at is None
                    and sla.resolution_due_at < now
                    and sla.resolution_breached_at is None
                ):
                    sla.resolution_breached_at = now
                    breach_events.append((
                        "sla.resolution_breached",
                        "Ticket resolution SLA breached",
                        (
                            f"Ticket {ticket.ticket_number} is still unresolved "
                            "after its resolution deadline "
                            f"({sla.resolution_due_at.isoformat()})."
                        ),
                    ))

                if not breach_events:
                    continue

                changed_fields = []
                if sla.first_response_breached_at:
                    changed_fields.append("first_response_breached_at")
                if sla.resolution_breached_at:
                    changed_fields.append("resolution_breached_at")
                sla.save(update_fields=list(set(changed_fields)))

                recipients = {
                    ticket.assigned_agent_id: ticket.assigned_agent,
                }
                memberships = CompanyMembership.objects.filter(
                    company_id=ticket.company_id,
                    is_active=True,
                    company__is_active=True,
                    role__slug__in=("company_admin", "manager"),
                ).select_related("user")
                for membership in memberships:
                    recipients[membership.user_id] = membership.user

                for action, title, body in breach_events:
                    for recipient in recipients.values():
                        Notification.objects.create(
                            company=ticket.company,
                            recipient=recipient,
                            title=title,
                            body=body,
                            kind="sla_breach",
                            ticket=ticket,
                        )

                    write_audit(
                        company=ticket.company,
                        actor=None,
                        action=action,
                        resource_type="Ticket",
                        resource_id=ticket.id,
                        details={
                            "ticket_number": ticket.ticket_number,
                            "sla_id": sla.id,
                            "deadline": (
                                sla.response_due_at.isoformat()
                                if action == "sla.first_response_breached"
                                else sla.resolution_due_at.isoformat()
                            ),
                        },
                    )
                    processed += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Processed {processed} SLA breach event(s)."
            )
        )
