<<<<<<< HEAD
# TeamBoard API

TeamBoard is a Django REST Framework backend for a B2B technical knowledge base. Companies register, receive an automatically generated API key and JWT access token, search curated question-and-answer entries, and have their searches logged. Platform administrators can view aggregate usage statistics.

## Technology

- Python, Django, Django REST Framework
- PostgreSQL
- `djangorestframework-simplejwt` for JWT access tokens
- `python-decouple` for environment-based settings

## Features

- Company registration with a Django `User` and one-to-one `Company` profile
- `post_save` signal generates a unique API key with `secrets.token_urlsafe(32)`
- Username/password login using Django `authenticate()`
- JWT-protected, case-insensitive search across KB questions and answers
- Atomic search logging, including searches returning zero results
- Admin-only usage summary based on `Company.role`, not Django `is_staff` or `is_superuser`

## Local setup

### 1. Clone and create a virtual environment

```bash
git clone <YOUR_REPOSITORY_URL>
cd <YOUR_PROJECT_DIRECTORY>
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

On Windows, activate with `venv\Scripts\activate` instead.

### 2. Configure environment variables

Copy `.env.example` to `.env` (or create `.env` in the same directory as `manage.py`):

```bash
cp .env.example .env
```

Example `.env` values (replace placeholders with your own credentials):

```dotenv
SECRET_KEY=replace-with-a-new-random-django-secret-key
DEBUG=True
DB_NAME=TeamBoard
DB_USER=postgres
DB_PASSWORD=replace-with-your-postgresql-password
DB_HOST=localhost
DB_PORT=5433
```

`5433` is the port used in the local development configuration; change it if your PostgreSQL server listens on `5432` or another port. Create the PostgreSQL database named by `DB_NAME` and ensure that the configured user can access it. Never commit `.env` or real credentials.

The Django `settings.py` should read these variables using `python-decouple`, for example:

```python
from decouple import config

SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
    }
}
```

### 3. Migrate and start the server

```bash
python manage.py check
python manage.py migrate
python manage.py runserver
```

Base URL: `http://127.0.0.1:8000/api/`

> A fresh database has no knowledge-base entries. Add sample `KBEntry` records before expecting search matches.

## Data models

| Model | Key fields | Purpose |
| --- | --- | --- |
| `Company` | `user`, `company_name`, `api_key`, `role`, `created_at` | B2B customer profile, API key, and application role |
| `KBEntry` | `question`, `answer`, `category`, `created_at` | Curated Q&A content |
| `QueryLog` | `company`, `search_term`, `results_count`, `queried_at` | Per-query usage tracking |

`Company.role` defaults to `client`. Registration must not allow callers to choose `admin`.

## API endpoints

### 1. Register company

`POST /api/auth/register/`  |  Public  |  Success: `201 Created`

```json
{
  "username": "acmecorp",
  "password": "securepass123",
  "company_name": "Acme Corp",
  "email": "dev@acmecorp.com"
}
```

Response (illustrative token values):

```json
{
  "username": "acmecorp",
  "company_name": "Acme Corp",
  "api_key": "<generated-api-key>",
  "access": "<jwt-access-token>"
}
```

A duplicate username returns `400 Bad Request`. Passwords are hashed using `User.objects.create_user()`. The User signal creates the Company and API key.

### 2. Login

`POST /api/auth/login/`  |  Public  |  Success: `200 OK`

```json
{
  "username": "apple",
  "password": "password@123"
}
```

Response:

```json
{
  "access": "<new-jwt-access-token>",
  "company_name": "Apple",
  "api_key": "<existing-api-key>"
}
```

Invalid credentials return `401 Unauthorized`. Login does not create a new Company or rotate its API key.

### 3. Query knowledge base

`POST /api/kb/query/`  |  Bearer JWT required  |  Success: `200 OK`

Header:

```http
Authorization: Bearer <jwt-access-token>
Content-Type: application/json
```

Body:

```json
{
  "search": "Django"
}
```

Example response when an entry matches:

```json
{
  "search": "Django",
  "count": 1,
  "results": [
    {
      "id": 1,
      "question": "What is Django ORM?",
      "answer": "Django ORM allows database operations using Python.",
      "category": "framework"
    }
  ]
}
```

Search uses `Q(question__icontains=term) | Q(answer__icontains=term)`. The matching count and `QueryLog` creation occur within `transaction.atomic()`. Missing/blank search returns `400`; no JWT returns `401`. No matches returns `200` with `count: 0` and `results: []`, **and is still logged**.

### 4. Admin usage summary

`GET /api/admin/usage-summary/`  |  Admin-role Bearer JWT required  |  Success: `200 OK`

Example response (illustrative counts):

```json
{
  "total_queries": 5,
  "active_companies": 1,
  "top_search_terms": [
    {"search_term": "Django", "count": 4},
    {"search_term": "Middleware", "count": 1}
  ]
}
```

A custom permission in `permissions.py` requires `request.user.company.role == Company.Role.ADMIN`. A regular `client` receives `403 Forbidden`. The summary uses `Count`, `aggregate`, `distinct`, and grouped `values().annotate()` queries to return the top five terms.

## Prepare demo data

Add a KB entry through Django shell:

```bash
python manage.py shell
```

```python
from TeamBoardApp.models import KBEntry
KBEntry.objects.create(
    question='What is Django ORM?',
    answer='Django ORM allows database operations using Python.',
    category='framework'
)
```

For local testing, an authorized operator can assign the platform admin role to an existing Company:

```python
from django.contrib.auth.models import User
from TeamBoardApp.models import Company
u = User.objects.get(username='acmecorp')
u.company.role = Company.Role.ADMIN
u.company.save(update_fields=['role'])
```

This is **only** an operator-controlled setup step, not a public API. Do not let registration requests set the role.

## Postman testing checklist

| Test | Expected |
| --- | --- |
| Register a new company | `201` and username, company name, API key, access token |
| Register duplicate username | `400` |
| Login with correct credentials | `200` and access token |
| Login with incorrect credentials | `401` |
| Query without JWT | `401` |
| Query with blank search and valid JWT | `400` |
| Query with unmatched term and valid JWT | `200`, zero results, QueryLog written |
| Client JWT on admin summary | `403` |
| Admin JWT on admin summary | `200` and usage counts |

In Postman, use **Authorization > No Auth** for registration/login. For protected endpoints choose **Bearer Token** and paste only the access token value, without quotation marks or the `Bearer` prefix.

## Security and implementation notes

- JWT **access** tokens authenticate protected endpoints. This assignment does not require refresh tokens.
- The API key is generated and returned as a company credential; the specified KB endpoint authenticates using JWT, **not the API key**.
- Keep `SECRET_KEY`, database passwords, and `.env` out of Git. Commit a placeholder-only `.env.example`.
- Do not expose the temporary public `/api/users/` testing endpoint in a submission.
- Passwords should never be returned by serializers or stored as plaintext.
- For a real deployment, add secret rotation, production-safe `DEBUG=False`, HTTPS, and appropriate credential management.

## Project files

Typical layout (adjust to the repository if different):

```text
TeamBoard/
├── manage.py
├── TeamBoard/             # Django project settings and root URLs
├── TeamBoardApp/          # models, serializers, views, signals, permissions, URLs
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Before submission

1. Ensure `requirements.txt` is up to date: `pip freeze > requirements.txt`.
2. Commit `.env.example` with placeholders and ensure `.env` is ignored.
3. Run `python manage.py check` and `python manage.py makemigrations --check --dry-run`.
4. Export the Postman collection for all four endpoints.
5. Verify the instructor can follow the setup instructions using a fresh PostgreSQL database.
=======
# TeamBoard
A Django REST Framework-based B2B Knowledge Base API with API key authentication, searchable Q&amp;A, query tracking, and admin analytics.
>>>>>>> edc6cdd624234d55abdfcc14b080f095a9c1f83f
