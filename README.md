# Multi-Tenant Event Marketplace

A single unified marketplace (like Eventbrite) where many organizing tenants
publish events into one shared, publicly searchable catalog, each tenant
also gets an isolated organizer dashboard scoped strictly to its own data.

## 1. Monorepo Layout

```
event-marketplace/
├── docker-compose.yml
├── .env.example
├── backend/                          # FastAPI service
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   │       └── 0001_init.py
│   └── app/
│       ├── main.py                   # FastAPI app factory, routers, middleware
│       ├── config.py                 # Pydantic settings
│       ├── database.py               # Engine / session / Base
│       ├── core/
│       │   ├── security.py           # JWT, password hashing
│       │   ├── deps.py               # Auth + tenant-context dependencies
│       │   └── redis_client.py       # Redis connection + distributed lock helper
│       ├── models/
│       │   ├── tenant.py
│       │   ├── user.py
│       │   ├── tenant_staff.py
│       │   ├── event.py
│       │   ├── ticket_tier.py
│       │   ├── booking.py
│       │   └── ticket.py
│       ├── schemas/
│       │   ├── event.py
│       │   ├── booking.py
│       │   └── organizer.py
│       ├── services/
│       │   ├── reservation_service.py   # Pipeline A: ticket lock
│       │   └── payment_service.py       # Pipeline B: webhook settlement
│       └── api/v1/
│           ├── router.py
│           ├── marketplace/
│           │   ├── events.py            # public browse/search/filter
│           │   └── bookings.py          # reserve + checkout
│           ├── organizer/
│           │   ├── events.py            # tenant-scoped CRUD
│           │   └── dashboard.py         # tenant-scoped analytics
│           └── webhooks/
│               └── payments.py          # Chapa/Stripe/Telebirr webhook
├── frontend/                         # React + TS + Vite + Tailwind
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.ts
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── types/
│       │   ├── event.ts
│       │   ├── tenant.ts
│       │   └── booking.ts
│       ├── api/
│       │   ├── client.ts
│       │   └── events.ts
│       ├── layouts/
│       │   ├── MarketplaceLayout.tsx
│       │   └── OrganizerLayout.tsx
│       ├── components/
│       │   ├── marketplace/
│       │   │   ├── EventCard.tsx
│       │   │   ├── EventGrid.tsx
│       │   │   └── FilterBar.tsx
│       │   └── organizer/
│       │       └── TenantGuard.tsx
│       ├── pages/
│       │   ├── MarketplaceHome.tsx
│       │   ├── EventDetail.tsx
│       │   └── organizer/
│       │       └── OrganizerDashboard.tsx
│       └── hooks/
│           └── useAuth.ts
└── infra/
    └── nginx/
        └── nginx.conf
```

### Tenancy model
**Shared database, shared schema**, isolation via a `tenant_id` foreign key
present on every tenant-owned table (`events`, `ticket_tiers` indirectly via
`event_id`, `bookings`, `tenant_staff`). Marketplace read paths never filter
by tenant (they aggregate all `published` events across tenants). Organizer
paths are *forced* through a dependency that injects the caller's verified
`tenant_id` and every ORM query is written as
`.where(Model.tenant_id == ctx.tenant_id)` — never trusted from the URL or
request body.

### Domain topology
Single primary domain (e.g. `app.example.com`), Nginx path-routes:
- `/` and `/api/v1/marketplace/*`, `/api/v1/auth/*` → public marketplace SPA + API
- `/organizer/*` (frontend route) and `/api/v1/organizer/*` (API) → same SPA,
  conditionally rendered organizer shell, tenant-scoped API
- `/api/v1/webhooks/*` → payment gateway callbacks (no user session, signature-verified)

One codebase, one deploy, one domain — tenant/organizer separation is
enforced in application logic, not infrastructure.
