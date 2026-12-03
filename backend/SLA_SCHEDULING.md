# SLA breach processing

Ticket SLA deadlines are stored when a ticket is created. The scheduled
management command checks overdue open/in-progress tickets, records each
breach once, and notifies the assigned agent plus active company admins
and managers. Re-running the command does not duplicate a recorded breach.

Run from the directory containing `manage.py`:

```bash
python manage.py process_sla_breaches
```

Schedule it with the deployment platform's cron/scheduler (for example,
every 5 minutes). Run it with the same environment variables and database
configuration as the Django application.

This command does not run automatically inside a web worker. A production
deployment must configure a scheduler to invoke it periodically.
