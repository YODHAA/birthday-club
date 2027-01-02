# 🎉 Birthday Club

**Birthday Club** is a responsive, installable **Progressive Web App (PWA)** designed to help teams organize, plan, and celebrate monthly birthdays together — without worrying about individual day-by-day dates.

Whether you're on desktop or mobile, teammates can check who's celebrating this month and next month, send wishes and emoji reactions, vote on cake flavors and party plans, share a laugh with monthly birthday jokes, and transparently track or contribute to the yearly celebration fund.

- **Live App**: https://birthdayapp-two.vercel.app
- **Install as an App**: Open the live link in Chrome/Edge/Safari and select **Install App** / **Add to Home Screen**.

---

## 🔐 How to Log In

### For Team Members
1. Open https://birthdayapp-two.vercel.app and stay on the **👥 Team Member** tab.
2. Enter **Your Name** (so teammates know who sent wishes and votes).
3. Enter the **Team Passcode**: `2050`
4. Click **Join the Celebration 🎉**.

### For Admins
- Switch to the **🔐 Admin** tab on the login screen (or click **🔐 Admin** in the top bar) and sign in with your Admin PIN. *(Contact your team admin for Admin access.)*

---

## ✨ Features

- **🎂 Monthly Birthday Spotlight & Calendar**
  - Month-based reminders (no specific birth day required) so the entire team can celebrate together each month.
  - Interactive 12-month calendar strip showing birthday counts per month, plus quick **This Month** and **Next Month** jump buttons.
- **🔔 Next-Month Birthday Reminder Banner**
  - Always-visible banner at the top of the app highlighting everyone whose birthday is coming up **next month**, with a one-click preview button.
- **💌 Birthday Wishes & Emoji Reactions**
  - Post birthday wishes and comments for everyone celebrating that month or tag a specific birthday star.
  - One-tap emoji reactions (`🎉 🎂 🥳 ❤️ 🔥 🎈 🍰 🙌`) on both the monthly celebration spotlight and individual wishes.
- **😂 Monthly Birthday Jokes**
  - Automatically displays a curated birthday joke whenever a teammate's birthday falls in the selected month, with a **Next Joke 🎲** shuffle button and an option for teammates to add custom inside jokes.
- **🗳️ Monthly Party Planner (Polls)**
  - Collaborative voting for **Cake Flavor**, **Celebration Day**, and **Venue / Format** with live vote percentages, voter names, and the ability to suggest new options (Admins can also create custom polls).
- **💰 Yearly Birthday Fund**
  - Starts at **₹0** by default and persists in **Neon Postgres** on Vercel (or local **SQLite** when run locally).
  - **Transparent view for all users**: see the current fund balance, total added, total spent this year, monthly spending breakdown, and full transaction ledger.
  - **Admin-only editing**: only Admins can add/set the balance, record monthly expenses (automatically updating the balance), and manage ledger entries.
- **💳 UPI & Razorpay Contributions**
  - **UPI**: Instant scannable UPI QR code + mobile deep link (`upi://pay?...`) for GPay, PhonePe, Paytm, and BHIM, paired with an **Admin Approval** queue that automatically credits the fund balance when approved.
  - **Razorpay**: Built-in Razorpay Checkout integration (includes Test/Demo mode out of the box, plus live/test API key configuration with HMAC-SHA256 verification in Admin Settings).
- **👥 Team Directory**
  - Searchable directory of all team members grouped by birth month and department.
- **⚙️ Admin Panel**
  - Approve or reject pending UPI contributions, record monthly expenses, update/set the total fund balance, add/edit/remove team members, and configure Team Name, UPI ID, Razorpay keys, Team Passcode, and Admin PIN.
- **📱 Responsive Web App & Installable PWA**
  - Mobile-first bottom navigation bar, desktop layout, offline-ready service worker, and home-screen install support on iOS, Android, and desktop.

---

## 💳 Razorpay Integration

- **Live Razorpay Payment Link**: https://rzp.io/rzp/HiDVZ6Ln (configured by default and editable anytime in **Admin → Settings → Razorpay Payment Link URL**).
- Teammates click **💳 Contribute via UPI / Razorpay → ⚡ Razorpay → ⚡ Pay Now on Razorpay ↗**, complete the payment, and click **I've Paid on Razorpay — Submit for Admin Approval** so the Admin can approve and credit it to the yearly Birthday Fund balance.
- **Optional Embedded Checkout & Webhook**: If you also want automatic instant crediting without Admin approval, add `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, and `RAZORPAY_WEBHOOK_SECRET` in **Admin → Settings** or Vercel Environment Variables and point a Razorpay Webhook (`payment.captured`) to `https://birthdayapp-two.vercel.app/api/webhooks/razorpay`.

---

## 🛠️ Tech Stack & Storage

- **Backend**: Python 3 (`http.server` locally, Vercel Serverless Function via `api/index.py` in production)
- **Database**:
  - **Production (Vercel)**: Free **Neon Postgres** (`psycopg2-binary` via `DATABASE_URL`)
  - **Local Development**: Built-in **SQLite** (`birthday_club.db`) — zero external dependencies required
- **Frontend**: Responsive HTML, CSS, vanilla JS, built-in SVG UPI QR generator (`public/qr.js`), and PWA (`manifest.json` + `sw.js`)

---

## 🚀 Run Locally

```bash
python3 app.py
```

Open **http://localhost:8080** in your browser.

---

## 🌍 Deploy Anywhere

**Birthday Club** is completely platform-agnostic — it runs on any container host, PaaS, serverless platform, or VPS using `PORT` (default `8080`), `/healthz` health checks, and either **PostgreSQL** (`DATABASE_URL`) or **SQLite** (`SQLITE_PATH`). See [`.env.example`](.env.example) for all supported environment variables.

- **Docker / Docker Compose (VPS, Coolify, Dokku, AWS ECS/App Runner)**:
  ```bash
  docker compose up -d --build
  ```
  Persists SQLite automatically in a Docker volume (`/data/birthday_club.db`), or set `DATABASE_URL` to connect any Postgres database.
- **Render**: Connect this repo using [`render.yaml`](render.yaml) (auto-configures `python3 app.py` and `/healthz`).
- **Railway / Heroku**: Connect this repo — detected automatically via [`Procfile`](Procfile) (`web: python3 app.py`) and [`requirements.txt`](requirements.txt).
- **Google Cloud Run**:
  ```bash
  gcloud run deploy birthday-club --source . --port 8080 --allow-unauthenticated
  ```
- **Fly.io**: `fly launch` detects [`Dockerfile`](Dockerfile) automatically; attach a volume at `/data` or set `DATABASE_URL`.
- **Vercel**: Uses [`vercel.json`](vercel.json) + `api/index.py` + `public/` with Neon Postgres (`DATABASE_URL`).
