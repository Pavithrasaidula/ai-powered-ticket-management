# Project structure

The repository keeps runtime code in its existing Django paths. Supporting guides and API documentation live under `docs/`; Postman requests live under `postman/`.

```text
ai-powered-ticket-management/
├── .github/
│   └── workflows/
│       └── backend-ci.yml          # Automated Django checks and tests
├── .env.example                    # Safe environment-variable template
├── .gitignore                      # Excludes secrets, caches and local DB
├── Dockerfile
├── docker-compose.yml
├── README.md                       # Project overview and quick start
├── requirements.txt                # Root dependency entry point
├── backend/
│   ├── manage.py                   # Django management entry point
│   ├── requirements.txt            # Python dependencies
│   ├── web/                        # Django project configuration
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   ├── api/                        # Main REST API application
│   │   ├── models.py               # Database models
│   │   ├── views.py                # Main API views
│   │   ├── live_chat_views.py      # Live-chat endpoints
│   │   ├── serializers.py          # Request/response serializers
│   │   ├── permissions.py          # Role and access rules
│   │   ├── selectors.py            # Query helpers
│   │   ├── urls.py                 # API route definitions
│   │   ├── services/               # Business logic and integrations
│   │   ├── migrations/             # Versioned database schema changes
│   │   ├── management/commands/    # Scheduled/admin commands
│   │   └── tests.py                # Automated API tests
│   ├── DEPLOYMENT.md               # Deployment and security checklist
│   └── SLA_SCHEDULING.md           # SLA scheduler instructions
├── docs/
│   ├── README.md                   # Documentation index
│   ├── API.md                      # API reference and endpoint map
│   └── PROJECT_STRUCTURE.md        # This guide
└── postman/
    ├── collections/                # Requests grouped by user workflow
    └── globals/                    # Shared Postman variables
```

## Where to put new files

- Django models, serializers, permissions, routes and views belong in `backend/api/`.
- Reusable business logic and external-service integrations belong in `backend/api/services/`.
- New schema changes must be generated as Django migrations in `backend/api/migrations/`; do not rename or manually reorder existing migration files.
- Django settings and root URL configuration belong in `backend/web/`.
- Management commands belong in `backend/api/management/commands/`.
- API guides, architecture notes and developer documentation belong in `docs/`.
- Deployment-specific instructions belong in `backend/DEPLOYMENT.md` or a focused guide under `docs/`.
- Postman requests and collections belong in `postman/collections/`.

## Keep out of Git

Never commit `.env`, virtual environments, Python cache folders, local SQLite databases, uploaded customer files, or credentials. Use `.env.example` only for placeholder variable names and safe sample values.

## Safe local update after a GitHub merge

From the local repository root:

```powershell
git checkout feature/backend-completion
git pull origin feature/backend-completion
```

Then from the repository root with the virtual environment active:

```powershell
python .\backend\manage.py migrate
python .\backend\manage.py check
python .\backend\manage.py test api
python .\backend\manage.py makemigrations --check --dry-run
```

If Git reports local changes, stop and review them before pulling; do not discard or clean files blindly.
