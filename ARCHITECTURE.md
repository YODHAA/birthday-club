# 🏗️ Birthday Club — System Architecture

This document captures the end-to-end architecture, design decisions, database schema, API surface, security model, and deployment topology for **Birthday Club** — a responsive, installable Progressive Web App (PWA) for monthly team birthday celebrations and shared fund tracking.

- **Live App**: https://birthdayapp-two.vercel.app
- **Source Repository**: https://github.com/YODHAA/birthday-club

---

## 1. High-Level Architecture

```mermaid
flowchart TB
    subgraph Client["Client (Desktop & Mobile Browser / Installed PWA)"]
        UI["Responsive SPA\n(public/index.html + styles.css + app.js)"]
        FX["Interactive Festive Canvas\n(Balloons, Ribbons, Sparkles, Pop FX)"]
        QR["Offline SVG UPI QR Encoder\n(public/qr.js)"]
        SW["Service Worker + Manifest\n(public/sw.js + manifest.json)"]
    end

    subgraph Vercel["Vercel Platform"]
        CDN["Vercel Edge CDN\n(Serves public/** static assets)"]
        FN["Python Serverless Function\n(api/index.py -> app.py)"]
    end

    subgraph Data["Dual-Engine Storage (db.py)"]
        NEON["Neon Postgres (Production)\nvia DATABASE_URL + psycopg2-binary"]
        SQLITE["SQLite (Local Dev)\nbirthday_club.db"]
    end

    subgraph External["Payment Integrations"]
        RZP_LINK["Razorpay Payment Link\n(rzp.io/rzp/HiDVZ6Ln)"]
        RZP_API["Razorpay Orders API &\nHMAC-SHA256 Webhook"]
        UPI["UPI Deep Links\n(GPay / PhonePe / Paytm / BHIM)"]
    end

    UI --> CDN
    UI -->|/api/* JSON REST| FN
    QR -.->|upi://pay?...| UPI
    UI -.->|Primary Pay CTA| RZP_LINK
    FN -->|Create Order / Verify| RZP_API
    RZP_API -->|POST /api/webhooks/razorpay| FN
    FN -->|Production| NEON
    FN -->|Local Dev| SQLITE
```

---

## 2. Key Architectural Decisions

| Area | Decision | Rationale |
|---|---|---|
| **App Delivery** | Responsive Web App + Installable PWA | Single codebase works on desktop browsers and installs like a native app on iOS/Android home screens without app-store overhead. |
| **Celebration Model** | Month-based (not day-specific) | Lets teams celebrate everyone born in a given month together, with an always-visible **Next-Month Reminder Banner** for advance planning. |
| **Authentication & RBAC** | Shared Team Passcode + Separate Admin PIN | Zero-friction onboarding for team members (enter name + passcode) while keeping fund editing, member management, and settings strictly Admin-only (`403` enforced on backend). |
| **Backend Runtime** | Zero-dependency Python `BaseHTTPRequestHandler` | Runs locally with `python3 app.py` (no framework install) and deploys directly to Vercel Python Functions via `api/index.py`. |
| **Database Layer** | Dual-Engine `DBConn` wrapper (`Neon Postgres` + `SQLite`) | Uses free **Neon Postgres** (`free_v3` via Vercel Marketplace) for permanent cloud persistence in production, with automatic fallback to local **SQLite** when `DATABASE_URL` is unset. |
| **Year Rollover** | Dynamic `currentYear` → `+2 years` + Automatic Carry-Forward | No hardcoded years anywhere; the UI always starts at today's year and unspent fund balances from prior years (`year < selected_year`) automatically carry forward into new years without redeployment. |
| **Fund Privacy** | Role-scoped backend filtering | All team members see the total fund balance, total added/spent, and monthly celebration expenses. Individual contributor names and the **Last 20 Recent Payments Overview** are returned **only** to Admins. |
| **Dynamic Jokes** | 60+ unique jokes per month, shuffled per login session | Combines 12 month-themed jokes + 48 dynamically personalized jokes (inserting that month's actual birthday stars) + custom team jokes, seeded by `SHA-256(session_token:month)` so each login surfaces fresh jokes. |
| **Payments** | Razorpay Payment Link + Optional Checkout/Webhook + Local UPI QR | Primary one-click **Razorpay Payment Link** + **Admin Approval** queue, optional embedded Razorpay Checkout with `HMAC-SHA256` signature & idempotent webhook, plus an offline pure-JS SVG UPI QR code generator (`public/qr.js`). |
| **Interactive Background** | Lightweight HTML5 Canvas + Frosted Glass UI | Animated gradient, floating pastel balloons/ribbons/orbs, pointer glow & sparkle trails, and click/tap emoji pops — with an `✨ FX: On/Off` toggle and `prefers-reduced-motion` support. |

---

## 3. Repository Structure

```text
birthday_app/
├── api/
│   └── index.py            # Vercel Python serverless entrypoint wrapping BirthdayAppHandler
├── public/
│   ├── index.html          # Responsive SPA shell, modals, and PWA metadata
│   ├── styles.css          # Festive design system, animated gradient, glassmorphism, responsive layout
│   ├── app.js              # Client state, interactive canvas FX, wishes, polls, fund, payments, admin UI
│   ├── qr.js               # Pure-JS standards-compliant QR encoder (Byte mode, ECC-M) -> inline SVG
│   ├── manifest.json       # PWA Web App Manifest ("Birthday Club")
│   ├── sw.js               # Service Worker (network-first static caching, live API pass-through)
│   └── icon.svg            # Vector app icon (maskable)
├── app.py                  # HTTP router, auth/session management, REST API, Razorpay webhook handler
├── db.py                   # Unified Postgres/SQLite DBConn wrapper, schema DDL, carry-forward fund math
├── jokes_bank.py           # 144 monthly jokes + 48 dynamic team joke templates + per-session shuffler
├── requirements.txt        # psycopg2-binary for Vercel Neon Postgres connectivity
├── vercel.json             # Rewrites /api/(.*) -> /api/index.py
├── README.md               # User guide, features, login instructions, Razorpay setup
└── ARCHITECTURE.md         # This architecture document
```

---

## 4. Database Schema

The schema runs identically on **Neon Postgres** (`SERIAL`, `DOUBLE PRECISION`) and **SQLite** (`INTEGER PRIMARY KEY AUTOINCREMENT`, `REAL`), initialized automatically on first startup.

```mermaid
erDiagram
    settings {
        TEXT key PK
        TEXT value
    }
    sessions {
        TEXT token PK
        TEXT role
        TEXT display_name
        TEXT created_at
    }
    members {
        INT id PK
        TEXT name
        INT birth_month
        TEXT department
        TEXT avatar_emoji
        TEXT avatar_color
        TEXT created_at
    }
    wishes {
        INT id PK
        INT month
        INT year
        INT target_member_id FK
        TEXT author_name
        TEXT message
        TEXT created_at
    }
    wish_reactions {
        INT id PK
        INT wish_id FK
        TEXT emoji
        TEXT reactor_name
        TEXT created_at
    }
    month_reactions {
        INT id PK
        INT month
        INT year
        TEXT emoji
        TEXT reactor_name
        TEXT created_at
    }
    jokes {
        INT id PK
        INT month
        TEXT text
        TEXT author_name
        TEXT created_at
    }
    fund_transactions {
        INT id PK
        TEXT tx_type
        FLOAT amount
        INT month
        INT year
        TEXT description
        TEXT payment_method
        TEXT contributor_name
        TEXT payment_ref
        TEXT status
        TEXT created_by
        TEXT created_at
        TEXT reviewed_at
    }
    polls {
        INT id PK
        INT month
        INT year
        TEXT title
        TEXT created_at
    }
    poll_options {
        INT id PK
        INT poll_id FK
        TEXT label
    }
    poll_votes {
        INT id PK
        INT poll_id FK
        INT option_id FK
        TEXT voter_name
        TEXT created_at
    }

    members ||--o{ wishes : "optional target"
    wishes ||--o{ wish_reactions : "has"
    polls ||--o{ poll_options : "contains"
    polls ||--o{ poll_votes : "receives"
    poll_options ||--o{ poll_votes : "selected in"
```

### Fund Calculation & Automatic Carry-Forward (`db.get_fund_summary`)
For any selected `year`:
- `carry_forward` = sum of all approved `credit` + `adjustment` − `expense` transactions where `year < selected_year`.
- `total_added` = `max(0, carry_forward) + sum(approved credits in selected_year)`.
- `total_expenses` = `sum(approved expenses in selected_year)`.
- `balance` = `carry_forward + sum(approved credits + adjustments in selected_year) - total_expenses`.
- Pending UPI/Razorpay link submissions (`status = 'pending'`) are excluded from `balance` until approved by an Admin.

---

## 5. REST API Surface

### Authentication
| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/auth/me` | Public | Returns current session role, display name, team name, currency, and active storage engine (`neon-postgres` or `sqlite`). |
| `POST` | `/api/auth/login` | Public | Authenticates `member` (Team Passcode + display name) or `admin` (Admin PIN); sets `HttpOnly; SameSite=Lax` cookie and returns session token. |
| `POST` | `/api/auth/logout` | Authenticated | Deletes session from DB and clears auth cookie. |

### Member & Celebration Endpoints
| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `GET` | `/api/dashboard?month=&year=` | Member / Admin | Returns birthday stars, next-month reminder stars, all members, month counts, session-shuffled dynamic jokes, reactions, wishes, party polls, fund summary, and role-scoped ledger. |
| `POST` | `/api/wishes` | Member / Admin | Posts a birthday wish for a month (optionally tagged to a specific member). |
| `POST` | `/api/wishes/:id/react` | Member / Admin | Toggles an emoji reaction on a wish. |
| `POST` | `/api/month-reactions` | Member / Admin | Toggles an emoji reaction on a month's spotlight. |
| `POST` | `/api/polls/:id/vote` | Member / Admin | Casts or updates the user's vote in a party planner poll. |
| `POST` | `/api/polls/:id/options` | Member / Admin | Suggests a new option in an existing poll. |
| `POST` | `/api/jokes` | Member / Admin | Adds a custom team joke for a specific month. |

### Payments & Webhooks
| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| `POST` | `/api/fund/contribute/upi` | Member / Admin | Submits a pending UPI contribution claim for Admin approval. |
| `POST` | `/api/fund/contribute/razorpay/link` | Member / Admin | Submits a pending Razorpay Payment Link contribution for Admin approval. |
| `POST` | `/api/fund/contribute/razorpay/create-order` | Member / Admin | Creates a Razorpay Order via REST API (or returns Demo Mode order if keys are unset). |
| `POST` | `/api/fund/contribute/razorpay/verify` | Member / Admin | Verifies `HMAC-SHA256(order_id\|payment_id)` signature and idempotently credits the fund. |
| `POST` | `/api/webhooks/razorpay` | Razorpay | Verifies `X-Razorpay-Signature` on raw payload bytes and idempotently credits `payment.captured` / `order.paid` events. |

### Admin-Only Endpoints (`403 Forbidden` for Non-Admins)
| Method | Endpoint | Purpose |
|---|---|---|
| `POST` / `PUT` / `DELETE` | `/api/admin/members[/:id]` | Add, update, or remove team members and their birth months. |
| `POST` | `/api/admin/fund/expense` | Record a monthly celebration expense (automatically deducts from balance). |
| `POST` | `/api/admin/fund/balance` | Add funds or set exact balance directly. |
| `POST` | `/api/admin/fund/edit-summary` | Directly edit `balance`, `total_added`, or `total_expenses` for the selected year. |
| `POST` | `/api/admin/fund/transactions/:id/review` | Approve (credits balance) or reject a pending UPI/Razorpay contribution. |
| `DELETE` | `/api/admin/fund/transactions/:id` | Delete a ledger entry (balance recalculates automatically). |
| `POST` | `/api/admin/polls` | Create a custom monthly party poll. |
| `DELETE` | `/api/admin/wishes/:id` | Moderate/remove a wish. |
| `DELETE` | `/api/admin/jokes/:id` | Remove a custom joke. |
| `GET` / `PUT` | `/api/admin/settings` | Read/update Team Name, currency, UPI ID, Razorpay Payment Link & API keys, Team Passcode, and Admin PIN. |

---

## 6. Security & Privacy Model

- **Credential Hashing**: Team Passcode and Admin PIN are stored as salted `PBKDF2-HMAC-SHA256` hashes (100,000 iterations) and compared with `secrets.compare_digest`.
- **Session Handling**: Cryptographically random 32-byte URL-safe tokens stored in `sessions` and delivered via `HttpOnly; SameSite=Lax` cookies (with `Authorization: Bearer` support).
- **Strict Role Enforcement**: All `/api/admin/*` routes call `require_auth(conn, admin_only=True)` on the server; UI controls are hidden for members and independently enforced by the API.
- **Contributor Privacy**: For non-admin sessions, `/api/dashboard` omits `recent_payments` and filters `transactions` to approved `expense` entries only — individual contributor names and payment references are never sent to member clients.
- **Zero Secrets in Git**: `.gitignore` excludes `.vercel/`, `.env*`, and `*.db`; `db.py` reads initial fallback passcodes and optional Razorpay keys from environment variables (`DATABASE_URL`, `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `DEFAULT_TEAM_PASSCODE`, `DEFAULT_ADMIN_PIN`).

---

## 7. Deployment & Environments

- **Production (Vercel + Neon Postgres)**:
  - Static files in `public/` served globally via Vercel Edge CDN.
  - `/api/*` rewritten via `vercel.json` to the Python serverless function in `api/index.py`.
  - Connected to **Neon Postgres** (`free_v3` plan, `iad1` region) via Vercel Marketplace (`DATABASE_URL` auto-injected across `production`, `preview`, and `development`).
- **Local Development**:
  - Run `python3 app.py` (uses Python 3 standard library + local `birthday_club.db` SQLite with zero external dependencies).
