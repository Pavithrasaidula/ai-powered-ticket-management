# Backend deployment checklist

## Install and migrate

From the `backend` directory:

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn web.wsgi:application
```

The repository-root `requirements.txt` delegates to `backend/requirements.txt`.

## Required environment

Set these values in the deployment platform's secret/environment settings.
Do not commit the `.env` file or secret values.

- `DJANGO_SECRET_KEY`: a long, random secret unique to the deployment
- `DJANGO_DEBUG=false`
- `DJANGO_ALLOWED_HOSTS`: comma-separated hostnames for the API
- `DB_ENGINE`: set to `mysql` when using MySQL; otherwise SQLite is selected
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`: required for MySQL

Optional integrations:

- `GEMINI_API_KEY`: enables AI support
- `GEMINI_MODEL`: defaults to `gemini-3.5-flash-lite`
- `GOOGLE_CLIENT_ID`: enables Google sign-in
- `TIME_ZONE`: defaults to `Asia/Kolkata`

## HTTPS security

Only enable these after HTTPS is correctly configured at the application or
reverse-proxy layer:

- `SECURE_SSL_REDIRECT=true`
- `SESSION_COOKIE_SECURE=true`
- `CSRF_COOKIE_SECURE=true`
- `SECURE_HSTS_SECONDS=31536000`

Set `DJANGO_ALLOWED_HOSTS` to the actual API hostnames. If TLS terminates at a
reverse proxy, configure the proxy and Django's secure-proxy handling together
to avoid redirect loops.

## SLA scheduling

SLA deadlines are recorded when tickets are created. Breach notifications and
escalation are processed by a management command; a web worker does not run it
automatically.

Schedule this command every 5 minutes (or at another suitable interval):

```bash
python manage.py process_sla_breaches
```

The command records each breach and sends in-app notifications to the assigned
agent and active company administrators/managers. Repeated runs do not duplicate
a recorded breach.

## Attachments and operational limitations

- Ticket attachments are limited to 5 files per message and 10 MB per file.
- The API checks common file signatures and serves downloads only after
  checking ticket membership and internal-note visibility.
- Signature checks are not malware scanning. Add an antivirus/content-scanning
  service before accepting untrusted files in a high-risk production environment.
- Store media on persistent private storage. Do not expose the media directory
  as a public static directory.
- Notifications currently use the in-app notification system; SMTP/email
  delivery is not configured.
- Ticket conversations and live chat both persist read receipts per reader
  when their message endpoints are fetched. A frontend should refresh/poll
  these endpoints to display updates; WebSocket push delivery is not included.
- Live chat is a REST polling workflow: customers start a waiting session,
  agents/admins accept it, participants exchange messages, and either
  participant can end it.
