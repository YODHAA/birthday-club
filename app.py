#!/usr/bin/env python3
import base64
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import signal
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import db
import jokes_bank

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")
PORT = int(os.environ.get("PORT", "8080"))
HOST = os.environ.get("HOST", "0.0.0.0")


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def get_razorpay_keys(conn):
    key_id = db.get_setting(conn, "razorpay_key_id", "").strip() or os.environ.get("RAZORPAY_KEY_ID", "").strip()
    key_secret = db.get_setting(conn, "razorpay_key_secret", "").strip() or os.environ.get("RAZORPAY_KEY_SECRET", "").strip()
    webhook_secret = db.get_setting(conn, "razorpay_webhook_secret", "").strip() or os.environ.get("RAZORPAY_WEBHOOK_SECRET", "").strip()
    return key_id, key_secret, webhook_secret


class BirthdayAppHandler(BaseHTTPRequestHandler):
    server_version = "BirthdayClub/1.0"

    def log_message(self, format, *args):
        # Clean concise request logs
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {self.address_string()} {format % args}")

    def send_json(self, data, status=200, extra_headers=None):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers:
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, message, status=400):
        self.send_json({"error": message}, status=status)

    def read_json_body(self):
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length == 0:
            return {}
        if length > 2_000_000:
            raise ValueError("Payload too large")
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def get_session(self, conn):
        token = None
        auth_header = self.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
        if not token and "Cookie" in self.headers:
            c = cookies.SimpleCookie()
            c.load(self.headers["Cookie"])
            if "bday_session" in c:
                token = c["bday_session"].value
        if not token:
            return None
        row = conn.execute(
            "SELECT token, role, display_name, created_at FROM sessions WHERE token = ?",
            (token,),
        ).fetchone()
        return dict(row) if row else None

    def require_auth(self, conn, admin_only=False):
        session = self.get_session(conn)
        if not session:
            self.send_error_json("Please sign in with the team passcode or admin PIN.", 401)
            return None
        if admin_only and session["role"] != "admin":
            self.send_error_json("Admin access required for this action.", 403)
            return None
        return session

    def serve_static(self, rel_path):
        clean = os.path.normpath(rel_path).lstrip("/")
        if clean in ("", "."):
            clean = "index.html"
        full_path = os.path.abspath(os.path.join(STATIC_DIR, clean))
        if not full_path.startswith(os.path.abspath(STATIC_DIR)):
            self.send_error_json("Forbidden", 403)
            return
        if not os.path.isfile(full_path):
            # SPA fallback for non-API paths
            full_path = os.path.join(STATIC_DIR, "index.html")
        mime, _ = mimetypes.guess_type(full_path)
        if full_path.endswith(".js"):
            mime = "application/javascript; charset=utf-8"
        elif full_path.endswith(".css"):
            mime = "text/css; charset=utf-8"
        elif full_path.endswith(".json"):
            mime = "application/manifest+json; charset=utf-8"
        elif full_path.endswith(".svg"):
            mime = "image/svg+xml"
        elif not mime:
            mime = "application/octet-stream"

        with open(full_path, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        if clean == "sw.js":
            self.send_header("Service-Worker-Allowed", "/")
            self.send_header("Cache-Control", "no-cache")
        else:
            self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    # ---------- GET ----------
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path in ("/healthz", "/api/health"):
            self.send_json({"status": "ok", "storage": db.storage_label()})
            return

        if not path.startswith("/api/"):
            self.serve_static(path)
            return

        conn = db.get_conn()
        try:
            if path == "/api/auth/me":
                session = self.get_session(conn)
                team_name = db.get_setting(conn, "team_name", "Birthday Club")
                currency = db.get_setting(conn, "currency_symbol", "₹")
                self.send_json({
                    "authenticated": session is not None,
                    "role": session["role"] if session else None,
                    "display_name": session["display_name"] if session else "",
                    "team_name": team_name,
                    "currency_symbol": currency,
                    "storage": db.storage_label(),
                })
                return

            if path == "/api/dashboard":
                session = self.require_auth(conn)
                if not session:
                    return
                now = datetime.now()
                try:
                    month = int(qs.get("month", [now.month])[0])
                    year = int(qs.get("year", [now.year])[0])
                except ValueError:
                    self.send_error_json("Invalid month or year", 400)
                    return
                if not (1 <= month <= 12):
                    self.send_error_json("Month must be between 1 and 12", 400)
                    return

                self.handle_dashboard(conn, session, month, year, now)
                return

            if path == "/api/admin/settings":
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                self.send_json({
                    "team_name": db.get_setting(conn, "team_name", "Birthday Club"),
                    "upi_id": db.get_setting(conn, "upi_id", "teamfund@upi"),
                    "upi_payee_name": db.get_setting(conn, "upi_payee_name", "Team Birthday Fund"),
                    "razorpay_payment_link": db.get_setting(conn, "razorpay_payment_link", "https://rzp.io/rzp/HiDVZ6Ln"),
                    "razorpay_key_id": db.get_setting(conn, "razorpay_key_id", ""),
                    "has_razorpay_secret": bool(db.get_setting(conn, "razorpay_key_secret", "")),
                    "currency_symbol": db.get_setting(conn, "currency_symbol", "₹"),
                })
                return

            self.send_error_json("Endpoint not found", 404)
        except Exception as e:
            self.send_error_json(f"Server error: {e}", 500)
        finally:
            conn.close()

    def handle_dashboard(self, conn, session, month, year, now):
        next_month = (month % 12) + 1
        next_year = year + 1 if month == 12 else year

        # Always compute real upcoming next month relative to current calendar month too
        real_next_month = (now.month % 12) + 1

        all_members = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name, birth_month, department, avatar_emoji, avatar_color, created_at FROM members ORDER BY birth_month ASC, LOWER(name) ASC"
            ).fetchall()
        ]
        birthday_stars = [m for m in all_members if m["birth_month"] == month]
        next_month_stars = [m for m in all_members if m["birth_month"] == next_month]
        upcoming_reminder_stars = [m for m in all_members if m["birth_month"] == real_next_month]

        month_counts = {str(m): 0 for m in range(1, 13)}
        for m in all_members:
            month_counts[str(m["birth_month"])] += 1

        db_jokes = [
            dict(r)
            for r in conn.execute(
                "SELECT id, month, text, author_name, created_at FROM jokes WHERE month = ? ORDER BY id ASC",
                (month,),
            ).fetchall()
        ]
        star_names = [m["name"] for m in birthday_stars]
        jokes = jokes_bank.get_dynamic_jokes(
            month=month,
            month_name=db.MONTH_NAMES[month],
            star_names=star_names,
            custom_jokes=db_jokes,
            seed_key=session["token"],
        )

        # Month-level emoji reactions
        mr_rows = conn.execute(
            "SELECT emoji, reactor_name FROM month_reactions WHERE month = ? AND year = ?",
            (month, year),
        ).fetchall()
        month_reactions_map = {}
        for r in mr_rows:
            e = r["emoji"]
            entry = month_reactions_map.setdefault(e, {"emoji": e, "count": 0, "reacted": False, "reactors": []})
            entry["count"] += 1
            entry["reactors"].append(r["reactor_name"])
            if r["reactor_name"].lower() == session["display_name"].lower():
                entry["reacted"] = True

        # Wishes + wish reactions
        wish_rows = conn.execute(
            """
            SELECT w.id, w.month, w.year, w.target_member_id, m.name AS target_member_name,
                   w.author_name, w.message, w.created_at
            FROM wishes w
            LEFT JOIN members m ON m.id = w.target_member_id
            WHERE w.month = ? AND w.year = ?
            ORDER BY w.id DESC
            """,
            (month, year),
        ).fetchall()
        wishes = []
        for wr in wish_rows:
            w = dict(wr)
            rx_rows = conn.execute(
                "SELECT emoji, reactor_name FROM wish_reactions WHERE wish_id = ?",
                (w["id"],),
            ).fetchall()
            rx_map = {}
            for r in rx_rows:
                e = r["emoji"]
                entry = rx_map.setdefault(e, {"emoji": e, "count": 0, "reacted": False})
                entry["count"] += 1
                if r["reactor_name"].lower() == session["display_name"].lower():
                    entry["reacted"] = True
            w["reactions"] = list(rx_map.values())
            wishes.append(w)

        # Party Planner Polls
        db.ensure_month_polls(conn, month, year)
        poll_rows = conn.execute(
            "SELECT id, title, month, year FROM polls WHERE month = ? AND year = ? ORDER BY id ASC",
            (month, year),
        ).fetchall()
        polls = []
        for pr in poll_rows:
            p = dict(pr)
            opts = conn.execute(
                "SELECT id, label FROM poll_options WHERE poll_id = ? ORDER BY id ASC",
                (p["id"],),
            ).fetchall()
            votes = conn.execute(
                "SELECT option_id, voter_name FROM poll_votes WHERE poll_id = ?",
                (p["id"],),
            ).fetchall()
            vote_by_opt = {}
            user_vote = None
            for v in votes:
                vote_by_opt.setdefault(v["option_id"], []).append(v["voter_name"])
                if v["voter_name"].lower() == session["display_name"].lower():
                    user_vote = v["option_id"]
            total_votes = len(votes)
            p["total_votes"] = total_votes
            p["user_vote"] = user_vote
            p["options"] = [
                {
                    "id": o["id"],
                    "label": o["label"],
                    "votes": len(vote_by_opt.get(o["id"], [])),
                    "voters": vote_by_opt.get(o["id"], []),
                    "percent": round((len(vote_by_opt.get(o["id"], [])) / total_votes) * 100) if total_votes else 0,
                }
                for o in opts
            ]
            polls.append(p)

        # Fund summary & privacy-scoped ledger
        fund = db.get_fund_summary(conn, year)
        is_admin = session["role"] == "admin"
        if is_admin:
            tx_rows = conn.execute(
                """
                SELECT id, tx_type, amount, month, year, description, payment_method,
                       contributor_name, payment_ref, status, created_by, created_at, reviewed_at
                FROM fund_transactions
                WHERE year = ?
                ORDER BY CASE WHEN status = 'pending' THEN 0 ELSE 1 END, id DESC
                LIMIT 100
                """,
                (year,),
            ).fetchall()
            transactions = [dict(r) for r in tx_rows]

            recent_pay_rows = conn.execute(
                """
                SELECT id, tx_type, amount, month, year, description, payment_method,
                       contributor_name, payment_ref, status, created_at
                FROM fund_transactions
                WHERE tx_type = 'credit' AND status = 'approved'
                ORDER BY id DESC
                LIMIT 20
                """
            ).fetchall()
            recent_payments = [dict(r) for r in recent_pay_rows]
        else:
            # Team members see only total balance & monthly expenses — never individual contributor payments
            tx_rows = conn.execute(
                """
                SELECT id, tx_type, amount, month, year, description, status, created_at
                FROM fund_transactions
                WHERE year = ? AND tx_type = 'expense' AND status = 'approved'
                ORDER BY id DESC
                LIMIT 50
                """,
                (year,),
            ).fetchall()
            transactions = [dict(r) for r in tx_rows]
            recent_payments = []

        razorpay_key_id, razorpay_key_secret, _ = get_razorpay_keys(conn)
        payment_config = {
            "upi_id": db.get_setting(conn, "upi_id", "teamfund@upi"),
            "upi_payee_name": db.get_setting(conn, "upi_payee_name", "Team Birthday Fund"),
            "razorpay_payment_link": db.get_setting(conn, "razorpay_payment_link", "https://rzp.io/rzp/HiDVZ6Ln"),
            "razorpay_key_id": razorpay_key_id,
            "razorpay_live": bool(razorpay_key_id and razorpay_key_secret),
            "currency_symbol": db.get_setting(conn, "currency_symbol", "₹"),
        }

        self.send_json({
            "month": month,
            "month_name": db.MONTH_NAMES[month],
            "year": year,
            "current_month": now.month,
            "current_month_name": db.MONTH_NAMES[now.month],
            "current_year": now.year,
            "next_month": next_month,
            "next_month_name": db.MONTH_NAMES[next_month],
            "next_year": next_year,
            "real_next_month": real_next_month,
            "real_next_month_name": db.MONTH_NAMES[real_next_month],
            "birthday_stars": birthday_stars,
            "next_month_stars": next_month_stars,
            "upcoming_reminder_stars": upcoming_reminder_stars,
            "all_members": all_members,
            "month_counts": month_counts,
            "jokes": jokes,
            "month_reactions": list(month_reactions_map.values()),
            "wishes": wishes,
            "polls": polls,
            "fund": fund,
            "transactions": transactions,
            "recent_payments": recent_payments,
            "payment_config": payment_config,
            "team_name": db.get_setting(conn, "team_name", "Birthday Club"),
            "session": {
                "role": session["role"],
                "display_name": session["display_name"],
            },
        })

    # ---------- POST ----------
    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        conn = db.get_conn()
        try:
            # Razorpay Webhook requires raw body bytes for HMAC-SHA256 verification
            if path == "/api/webhooks/razorpay":
                length = int(self.headers.get("Content-Length", "0") or "0")
                raw_body = self.rfile.read(length) if length > 0 else b""
                sig = (self.headers.get("X-Razorpay-Signature") or "").strip()
                _, _, webhook_secret = get_razorpay_keys(conn)
                if not webhook_secret:
                    self.send_error_json("Razorpay webhook secret not configured.", 400)
                    return
                expected = hmac.new(webhook_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
                if not hmac.compare_digest(expected, sig):
                    self.send_error_json("Invalid webhook signature.", 401)
                    return

                event_data = json.loads(raw_body.decode("utf-8"))
                event = event_data.get("event", "")
                if event in ("payment.captured", "order.paid"):
                    payment = (event_data.get("payload", {}).get("payment", {}) or {}).get("entity", {})
                    pay_id = (payment.get("id") or "").strip()
                    amount_paise = payment.get("amount") or 0
                    notes = payment.get("notes") or {}
                    if pay_id and amount_paise > 0:
                        existing = conn.execute(
                            "SELECT id FROM fund_transactions WHERE payment_ref = ? AND payment_method = 'razorpay'",
                            (pay_id,),
                        ).fetchone()
                        if not existing:
                            now = datetime.now()
                            year = int(notes.get("year") or now.year)
                            month = int(notes.get("month") or now.month)
                            contributor = str(notes.get("contributor") or "Team Member")[:60]
                            if str(notes.get("anonymous", "")).lower() in ("true", "1"):
                                contributor = "Anonymous"
                            note = str(notes.get("note") or "Razorpay birthday fund contribution")[:200]
                            conn.execute(
                                """
                                INSERT INTO fund_transactions
                                (tx_type, amount, month, year, description, payment_method, contributor_name, payment_ref, status, created_by, created_at, reviewed_at)
                                VALUES ('credit', ?, ?, ?, ?, 'razorpay', ?, ?, 'approved', 'razorpay_webhook', ?, ?)
                                """,
                                (round(amount_paise / 100.0, 2), month, year, note, contributor, pay_id, now_iso(), now_iso()),
                            )
                            conn.commit()
                self.send_json({"ok": True})
                return

            body = self.read_json_body()

            # Auth: Login
            if path == "/api/auth/login":
                mode = (body.get("mode") or "member").strip().lower()
                passcode = (body.get("passcode") or "").strip()
                display_name = (body.get("display_name") or "").strip()

                if mode not in ("member", "admin"):
                    self.send_error_json("Invalid login mode", 400)
                    return
                if not passcode:
                    self.send_error_json("Passcode / PIN is required.", 400)
                    return

                if mode == "admin":
                    stored = db.get_setting(conn, "admin_pin_hash", "")
                    if not db.verify_secret(passcode, stored):
                        self.send_error_json("Invalid Admin PIN.", 401)
                        return
                    if not display_name:
                        display_name = "Admin"
                else:
                    stored = db.get_setting(conn, "team_passcode_hash", "")
                    if not db.verify_secret(passcode, stored):
                        self.send_error_json("Invalid Team Passcode.", 401)
                        return
                    if not display_name:
                        self.send_error_json("Please enter your name so teammates know who sent wishes!", 400)
                        return

                token = secrets.token_urlsafe(32)
                conn.execute(
                    "INSERT INTO sessions (token, role, display_name, created_at) VALUES (?, ?, ?, ?)",
                    (token, mode, display_name[:60], now_iso()),
                )
                conn.commit()
                is_https = (self.headers.get("X-Forwarded-Proto", "").lower() == "https")
                secure_flag = "; Secure" if is_https else ""
                cookie_val = f"bday_session={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000{secure_flag}"
                self.send_json(
                    {"ok": True, "role": mode, "display_name": display_name[:60], "token": token},
                    extra_headers=[("Set-Cookie", cookie_val)],
                )
                return

            # Auth: Logout
            if path == "/api/auth/logout":
                session = self.get_session(conn)
                if session:
                    conn.execute("DELETE FROM sessions WHERE token = ?", (session["token"],))
                    conn.commit()
                self.send_json(
                    {"ok": True},
                    extra_headers=[("Set-Cookie", "bday_session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0")],
                )
                return

            # Wishes
            if path == "/api/wishes":
                session = self.require_auth(conn)
                if not session:
                    return
                month = int(body.get("month", datetime.now().month))
                year = int(body.get("year", datetime.now().year))
                message = (body.get("message") or "").strip()
                target_member_id = body.get("target_member_id")
                if target_member_id in ("", None, 0, "0"):
                    target_member_id = None
                else:
                    target_member_id = int(target_member_id)
                if not message:
                    self.send_error_json("Please write a birthday message!", 400)
                    return
                if not (1 <= month <= 12):
                    self.send_error_json("Invalid month", 400)
                    return
                wish_id = conn.insert_returning_id(
                    "INSERT INTO wishes (month, year, target_member_id, author_name, message, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (month, year, target_member_id, session["display_name"], message[:600], now_iso()),
                )
                conn.commit()
                self.send_json({"ok": True, "id": wish_id}, 201)
                return

            # Wish emoji reaction toggle
            m_wish_rx = re.match(r"^/api/wishes/(\d+)/react$", path)
            if m_wish_rx:
                session = self.require_auth(conn)
                if not session:
                    return
                wish_id = int(m_wish_rx.group(1))
                emoji = (body.get("emoji") or "").strip()
                if not emoji or len(emoji) > 12:
                    self.send_error_json("Invalid emoji", 400)
                    return
                existing = conn.execute(
                    "SELECT id FROM wish_reactions WHERE wish_id = ? AND emoji = ? AND LOWER(reactor_name) = LOWER(?)",
                    (wish_id, emoji, session["display_name"]),
                ).fetchone()
                if existing:
                    conn.execute("DELETE FROM wish_reactions WHERE id = ?", (existing["id"],))
                    toggled = False
                else:
                    conn.execute(
                        "INSERT INTO wish_reactions (wish_id, emoji, reactor_name, created_at) VALUES (?, ?, ?, ?)",
                        (wish_id, emoji, session["display_name"], now_iso()),
                    )
                    toggled = True
                conn.commit()
                self.send_json({"ok": True, "reacted": toggled})
                return

            # Month-level emoji reaction toggle
            if path == "/api/month-reactions":
                session = self.require_auth(conn)
                if not session:
                    return
                month = int(body.get("month", datetime.now().month))
                year = int(body.get("year", datetime.now().year))
                emoji = (body.get("emoji") or "").strip()
                if not emoji or len(emoji) > 12 or not (1 <= month <= 12):
                    self.send_error_json("Invalid reaction", 400)
                    return
                existing = conn.execute(
                    "SELECT id FROM month_reactions WHERE month = ? AND year = ? AND emoji = ? AND LOWER(reactor_name) = LOWER(?)",
                    (month, year, emoji, session["display_name"]),
                ).fetchone()
                if existing:
                    conn.execute("DELETE FROM month_reactions WHERE id = ?", (existing["id"],))
                    toggled = False
                else:
                    conn.execute(
                        "INSERT INTO month_reactions (month, year, emoji, reactor_name, created_at) VALUES (?, ?, ?, ?, ?)",
                        (month, year, emoji, session["display_name"], now_iso()),
                    )
                    toggled = True
                conn.commit()
                self.send_json({"ok": True, "reacted": toggled})
                return

            # Poll vote
            m_poll_vote = re.match(r"^/api/polls/(\d+)/vote$", path)
            if m_poll_vote:
                session = self.require_auth(conn)
                if not session:
                    return
                poll_id = int(m_poll_vote.group(1))
                option_id = int(body.get("option_id", 0))
                opt = conn.execute(
                    "SELECT id FROM poll_options WHERE id = ? AND poll_id = ?",
                    (option_id, poll_id),
                ).fetchone()
                if not opt:
                    self.send_error_json("Invalid poll option", 400)
                    return
                conn.execute(
                    "DELETE FROM poll_votes WHERE poll_id = ? AND LOWER(voter_name) = LOWER(?)",
                    (poll_id, session["display_name"]),
                )
                conn.execute(
                    "INSERT INTO poll_votes (poll_id, option_id, voter_name, created_at) VALUES (?, ?, ?, ?)",
                    (poll_id, option_id, session["display_name"], now_iso()),
                )
                conn.commit()
                self.send_json({"ok": True})
                return

            # Add option to existing poll
            m_poll_opt = re.match(r"^/api/polls/(\d+)/options$", path)
            if m_poll_opt:
                session = self.require_auth(conn)
                if not session:
                    return
                poll_id = int(m_poll_opt.group(1))
                label = (body.get("label") or "").strip()
                if not label:
                    self.send_error_json("Option text is required.", 400)
                    return
                opt_id = conn.insert_returning_id(
                    "INSERT INTO poll_options (poll_id, label) VALUES (?, ?)",
                    (poll_id, label[:80]),
                )
                conn.commit()
                self.send_json({"ok": True, "id": opt_id}, 201)
                return

            # Add custom joke
            if path == "/api/jokes":
                session = self.require_auth(conn)
                if not session:
                    return
                month = int(body.get("month", datetime.now().month))
                text = (body.get("text") or "").strip()
                if not text or not (1 <= month <= 12):
                    self.send_error_json("Valid month and joke text are required.", 400)
                    return
                joke_id = conn.insert_returning_id(
                    "INSERT INTO jokes (month, text, author_name, created_at) VALUES (?, ?, ?, ?)",
                    (month, text[:400], session["display_name"], now_iso()),
                )
                conn.commit()
                self.send_json({"ok": True, "id": joke_id}, 201)
                return

            # UPI or Razorpay Link Contribution (pending admin approval)
            if path in ("/api/fund/contribute/upi", "/api/fund/contribute/razorpay/link"):
                session = self.require_auth(conn)
                if not session:
                    return
                amount = float(body.get("amount", 0))
                if amount <= 0 or amount > 1_000_000:
                    self.send_error_json("Please enter a valid positive amount.", 400)
                    return
                year = int(body.get("year", datetime.now().year))
                month = body.get("month")
                month = int(month) if month else datetime.now().month
                contributor = (body.get("contributor_name") or session["display_name"]).strip()[:60]
                if body.get("anonymous"):
                    contributor = "Anonymous"
                is_rzp = path.endswith("/razorpay/link")
                method = "razorpay" if is_rzp else "upi"
                default_note = "Razorpay birthday fund contribution" if is_rzp else "UPI birthday fund contribution"
                note = (body.get("note") or default_note).strip()[:200]
                payment_ref = (body.get("payment_ref") or "").strip()[:80]

                tx_id = conn.insert_returning_id(
                    """
                    INSERT INTO fund_transactions
                    (tx_type, amount, month, year, description, payment_method, contributor_name, payment_ref, status, created_by, created_at)
                    VALUES ('credit', ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
                    """,
                    (round(amount, 2), month, year, note, method, contributor, payment_ref, session["display_name"], now_iso()),
                )
                conn.commit()
                self.send_json({"ok": True, "id": tx_id, "status": "pending"}, 201)
                return

            # Razorpay Create Order
            if path == "/api/fund/contribute/razorpay/create-order":
                session = self.require_auth(conn)
                if not session:
                    return
                amount = float(body.get("amount", 0))
                if amount <= 0 or amount > 1_000_000:
                    self.send_error_json("Please enter a valid positive amount.", 400)
                    return
                key_id, key_secret, _ = get_razorpay_keys(conn)
                amount_paise = int(round(amount * 100))

                if key_id and key_secret:
                    now = datetime.now()
                    payload = json.dumps({
                        "amount": amount_paise,
                        "currency": "INR",
                        "receipt": f"bday_{secrets.token_hex(6)}",
                        "notes": {
                            "contributor": (body.get("contributor_name") or session["display_name"])[:60],
                            "note": (body.get("note") or "Birthday Fund")[:120],
                            "year": str(body.get("year") or now.year),
                            "month": str(body.get("month") or now.month),
                            "anonymous": "true" if body.get("anonymous") else "false",
                        },
                    }).encode("utf-8")
                    auth_b64 = base64.b64encode(f"{key_id}:{key_secret}".encode("utf-8")).decode("ascii")
                    req = urllib.request.Request(
                        "https://api.razorpay.com/v1/orders",
                        data=payload,
                        headers={
                            "Content-Type": "application/json",
                            "Authorization": f"Basic {auth_b64}",
                        },
                        method="POST",
                    )
                    try:
                        with urllib.request.urlopen(req, timeout=10) as resp:
                            order = json.loads(resp.read().decode("utf-8"))
                        self.send_json({
                            "demo_mode": False,
                            "key_id": key_id,
                            "order_id": order["id"],
                            "amount": order["amount"],
                            "currency": order.get("currency", "INR"),
                        })
                        return
                    except urllib.error.URLError as e:
                        self.send_error_json(f"Could not reach Razorpay API: {e}", 502)
                        return
                else:
                    # Demo / Test mode so team can test the end-to-end Razorpay flow before adding live keys
                    self.send_json({
                        "demo_mode": True,
                        "key_id": key_id or "rzp_test_demo",
                        "order_id": f"order_demo_{secrets.token_hex(6)}",
                        "amount": amount_paise,
                        "currency": "INR",
                    })
                    return

            # Razorpay Verify & Credit
            if path == "/api/fund/contribute/razorpay/verify":
                session = self.require_auth(conn)
                if not session:
                    return
                amount = float(body.get("amount", 0))
                if amount <= 0:
                    self.send_error_json("Invalid amount", 400)
                    return
                order_id = (body.get("razorpay_order_id") or "").strip()
                payment_id = (body.get("razorpay_payment_id") or "").strip()
                signature = (body.get("razorpay_signature") or "").strip()
                demo_mode = bool(body.get("demo_mode"))

                _, key_secret, _ = get_razorpay_keys(conn)
                if key_secret and not demo_mode:
                    expected = hmac.new(
                        key_secret.encode("utf-8"),
                        f"{order_id}|{payment_id}".encode("utf-8"),
                        hashlib.sha256,
                    ).hexdigest()
                    if not hmac.compare_digest(expected, signature):
                        self.send_error_json("Razorpay signature verification failed.", 400)
                        return

                ref = payment_id or f"pay_demo_{secrets.token_hex(5)}"
                existing = conn.execute(
                    "SELECT id FROM fund_transactions WHERE payment_ref = ? AND payment_method = 'razorpay'",
                    (ref,),
                ).fetchone()
                if existing:
                    self.send_json({"ok": True, "id": existing["id"], "status": "approved", "duplicate": True}, 200)
                    return

                year = int(body.get("year", datetime.now().year))
                month = int(body.get("month") or datetime.now().month)
                contributor = "Anonymous" if body.get("anonymous") else (body.get("contributor_name") or session["display_name"]).strip()[:60]
                note = (body.get("note") or "Razorpay birthday fund contribution").strip()[:200]
                if demo_mode:
                    note = f"{note} (Test Mode)"

                tx_id = conn.insert_returning_id(
                    """
                    INSERT INTO fund_transactions
                    (tx_type, amount, month, year, description, payment_method, contributor_name, payment_ref, status, created_by, created_at, reviewed_at)
                    VALUES ('credit', ?, ?, ?, ?, 'razorpay', ?, ?, 'approved', ?, ?, ?)
                    """,
                    (round(amount, 2), month, year, note, contributor, ref, session["display_name"], now_iso(), now_iso()),
                )
                conn.commit()
                self.send_json({"ok": True, "id": tx_id, "status": "approved"}, 201)
                return

            # ---------- ADMIN ENDPOINTS ----------
            if path == "/api/admin/members":
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                name = (body.get("name") or "").strip()
                birth_month = int(body.get("birth_month", 0))
                department = (body.get("department") or "").strip()[:60]
                avatar_emoji = (body.get("avatar_emoji") or "🎂").strip()[:8]
                avatar_color = (body.get("avatar_color") or "#6366f1").strip()[:20]
                if not name or not (1 <= birth_month <= 12):
                    self.send_error_json("Name and valid birth month (1-12) are required.", 400)
                    return
                mem_id = conn.insert_returning_id(
                    "INSERT INTO members (name, birth_month, department, avatar_emoji, avatar_color, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (name[:80], birth_month, department, avatar_emoji, avatar_color, now_iso()),
                )
                conn.commit()
                self.send_json({"ok": True, "id": mem_id}, 201)
                return

            if path == "/api/admin/fund/expense":
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                amount = float(body.get("amount", 0))
                month = int(body.get("month", datetime.now().month))
                year = int(body.get("year", datetime.now().year))
                description = (body.get("description") or "").strip()
                if amount <= 0 or not (1 <= month <= 12) or not description:
                    self.send_error_json("Valid positive amount, month, and description are required.", 400)
                    return
                exp_id = conn.insert_returning_id(
                    """
                    INSERT INTO fund_transactions
                    (tx_type, amount, month, year, description, payment_method, contributor_name, status, created_by, created_at, reviewed_at)
                    VALUES ('expense', ?, ?, ?, ?, 'admin', '', 'approved', ?, ?, ?)
                    """,
                    (round(amount, 2), month, year, description[:200], session["display_name"], now_iso(), now_iso()),
                )
                conn.commit()
                self.send_json({"ok": True, "id": exp_id, "fund": db.get_fund_summary(conn, year)}, 201)
                return

            if path == "/api/admin/fund/edit-summary":
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                field = (body.get("field") or "").strip().lower()
                target_val = float(body.get("value", 0))
                year = int(body.get("year", datetime.now().year))
                month = int(body.get("month") or datetime.now().month)
                note = (body.get("description") or "").strip()

                if field not in ("balance", "total_added", "total_expenses"):
                    self.send_error_json("Field must be 'balance', 'total_added', or 'total_expenses'.", 400)
                    return
                if field in ("total_added", "total_expenses") and target_val < 0:
                    self.send_error_json("Amount cannot be negative.", 400)
                    return

                summary = db.get_fund_summary(conn, year)
                if field == "total_added":
                    delta = round(target_val - summary["total_added"], 2)
                    if delta != 0:
                        desc = note or f"Admin edited Total Added to {target_val:.2f}"
                        conn.execute(
                            """
                            INSERT INTO fund_transactions
                            (tx_type, amount, month, year, description, payment_method, contributor_name, status, created_by, created_at, reviewed_at)
                            VALUES ('credit', ?, ?, ?, ?, 'admin', 'Admin Adjustment', 'approved', ?, ?, ?)
                            """,
                            (delta, month, year, desc[:200], session["display_name"], now_iso(), now_iso()),
                        )
                elif field == "total_expenses":
                    delta = round(target_val - summary["total_expenses"], 2)
                    if delta != 0:
                        desc = note or f"Admin edited Total Spent to {target_val:.2f}"
                        conn.execute(
                            """
                            INSERT INTO fund_transactions
                            (tx_type, amount, month, year, description, payment_method, contributor_name, status, created_by, created_at, reviewed_at)
                            VALUES ('expense', ?, ?, ?, ?, 'admin', '', 'approved', ?, ?, ?)
                            """,
                            (delta, month, year, desc[:200], session["display_name"], now_iso(), now_iso()),
                        )
                elif field == "balance":
                    delta = round(target_val - summary["balance"], 2)
                    if delta != 0:
                        desc = note or f"Admin set Current Fund Balance to {target_val:.2f}"
                        conn.execute(
                            """
                            INSERT INTO fund_transactions
                            (tx_type, amount, month, year, description, payment_method, contributor_name, status, created_by, created_at, reviewed_at)
                            VALUES ('adjustment', ?, ?, ?, ?, 'admin', 'Admin Adjustment', 'approved', ?, ?, ?)
                            """,
                            (delta, month, year, desc[:200], session["display_name"], now_iso(), now_iso()),
                        )

                conn.commit()
                self.send_json({"ok": True, "fund": db.get_fund_summary(conn, year)}, 200)
                return

            if path == "/api/admin/fund/balance":
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                mode = (body.get("mode") or "add").strip().lower()
                amount = float(body.get("amount", 0))
                year = int(body.get("year", datetime.now().year))
                month = body.get("month")
                month = int(month) if month else datetime.now().month
                description = (body.get("description") or "").strip()

                if mode == "set":
                    current_balance = db.get_fund_summary(conn, year)["balance"]
                    delta = round(amount - current_balance, 2)
                    if delta == 0:
                        self.send_json({"ok": True, "fund": db.get_fund_summary(conn, year)})
                        return
                    desc = description or f"Admin set balance to {amount:.2f}"
                    conn.execute(
                        """
                        INSERT INTO fund_transactions
                        (tx_type, amount, month, year, description, payment_method, contributor_name, status, created_by, created_at, reviewed_at)
                        VALUES ('adjustment', ?, ?, ?, ?, 'admin', 'Admin', 'approved', ?, ?, ?)
                        """,
                        (delta, month, year, desc[:200], session["display_name"], now_iso(), now_iso()),
                    )
                else:
                    if amount <= 0:
                        self.send_error_json("Amount must be greater than 0.", 400)
                        return
                    desc = description or "Admin fund deposit"
                    contributor = (body.get("contributor_name") or "Admin").strip()[:60]
                    conn.execute(
                        """
                        INSERT INTO fund_transactions
                        (tx_type, amount, month, year, description, payment_method, contributor_name, status, created_by, created_at, reviewed_at)
                        VALUES ('credit', ?, ?, ?, ?, 'admin', ?, 'approved', ?, ?, ?)
                        """,
                        (round(amount, 2), month, year, desc[:200], contributor, session["display_name"], now_iso(), now_iso()),
                    )
                conn.commit()
                self.send_json({"ok": True, "fund": db.get_fund_summary(conn, year)}, 201)
                return

            m_review = re.match(r"^/api/admin/fund/transactions/(\d+)/review$", path)
            if m_review:
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                tx_id = int(m_review.group(1))
                action = (body.get("action") or "").strip().lower()
                if action not in ("approve", "reject"):
                    self.send_error_json("Action must be 'approve' or 'reject'.", 400)
                    return
                new_status = "approved" if action == "approve" else "rejected"
                conn.execute(
                    "UPDATE fund_transactions SET status = ?, reviewed_at = ? WHERE id = ? AND status = 'pending'",
                    (new_status, now_iso(), tx_id),
                )
                conn.commit()
                self.send_json({"ok": True, "status": new_status})
                return

            if path == "/api/admin/polls":
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                month = int(body.get("month", datetime.now().month))
                year = int(body.get("year", datetime.now().year))
                title = (body.get("title") or "").strip()
                options = [str(o).strip() for o in (body.get("options") or []) if str(o).strip()]
                if not title or len(options) < 2:
                    self.send_error_json("Poll title and at least 2 options are required.", 400)
                    return
                poll_id = conn.insert_returning_id(
                    "INSERT INTO polls (month, year, title, created_at) VALUES (?, ?, ?, ?)",
                    (month, year, title[:100], now_iso()),
                )
                for o in options[:10]:
                    conn.execute("INSERT INTO poll_options (poll_id, label) VALUES (?, ?)", (poll_id, o[:80]))
                conn.commit()
                self.send_json({"ok": True, "id": poll_id}, 201)
                return

            self.send_error_json("Endpoint not found", 404)
        except ValueError as e:
            self.send_error_json(str(e), 400)
        except Exception as e:
            self.send_error_json(f"Server error: {e}", 500)
        finally:
            conn.close()

    # ---------- PUT ----------
    def do_PUT(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        conn = db.get_conn()
        try:
            body = self.read_json_body()

            m_member = re.match(r"^/api/admin/members/(\d+)$", path)
            if m_member:
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                member_id = int(m_member.group(1))
                name = (body.get("name") or "").strip()
                birth_month = int(body.get("birth_month", 0))
                department = (body.get("department") or "").strip()[:60]
                avatar_emoji = (body.get("avatar_emoji") or "🎂").strip()[:8]
                avatar_color = (body.get("avatar_color") or "#6366f1").strip()[:20]
                if not name or not (1 <= birth_month <= 12):
                    self.send_error_json("Name and valid birth month (1-12) are required.", 400)
                    return
                conn.execute(
                    "UPDATE members SET name = ?, birth_month = ?, department = ?, avatar_emoji = ?, avatar_color = ? WHERE id = ?",
                    (name[:80], birth_month, department, avatar_emoji, avatar_color, member_id),
                )
                conn.commit()
                self.send_json({"ok": True})
                return

            if path == "/api/admin/settings":
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                for key in ("team_name", "upi_id", "upi_payee_name", "razorpay_payment_link", "razorpay_key_id", "currency_symbol"):
                    if key in body and body[key] is not None:
                        db.set_setting(conn, key, str(body[key]).strip()[:200])
                if body.get("razorpay_key_secret"):
                    db.set_setting(conn, "razorpay_key_secret", str(body["razorpay_key_secret"]).strip()[:120])
                if body.get("new_team_passcode"):
                    db.set_setting(conn, "team_passcode_hash", db.hash_secret(str(body["new_team_passcode"]).strip()))
                if body.get("new_admin_pin"):
                    db.set_setting(conn, "admin_pin_hash", db.hash_secret(str(body["new_admin_pin"]).strip()))
                conn.commit()
                self.send_json({"ok": True})
                return

            self.send_error_json("Endpoint not found", 404)
        except ValueError as e:
            self.send_error_json(str(e), 400)
        except Exception as e:
            self.send_error_json(f"Server error: {e}", 500)
        finally:
            conn.close()

    # ---------- DELETE ----------
    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        conn = db.get_conn()
        try:
            m_member = re.match(r"^/api/admin/members/(\d+)$", path)
            if m_member:
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                conn.execute("DELETE FROM members WHERE id = ?", (int(m_member.group(1)),))
                conn.commit()
                self.send_json({"ok": True})
                return

            m_tx = re.match(r"^/api/admin/fund/transactions/(\d+)$", path)
            if m_tx:
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                conn.execute("DELETE FROM fund_transactions WHERE id = ?", (int(m_tx.group(1)),))
                conn.commit()
                self.send_json({"ok": True})
                return

            m_wish = re.match(r"^/api/admin/wishes/(\d+)$", path)
            if m_wish:
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                conn.execute("DELETE FROM wishes WHERE id = ?", (int(m_wish.group(1)),))
                conn.commit()
                self.send_json({"ok": True})
                return

            m_joke = re.match(r"^/api/admin/jokes/(\d+)$", path)
            if m_joke:
                session = self.require_auth(conn, admin_only=True)
                if not session:
                    return
                conn.execute("DELETE FROM jokes WHERE id = ?", (int(m_joke.group(1)),))
                conn.commit()
                self.send_json({"ok": True})
                return

            self.send_error_json("Endpoint not found", 404)
        except Exception as e:
            self.send_error_json(f"Server error: {e}", 500)
        finally:
            conn.close()


def main():
    db.init_db()
    server = ThreadingHTTPServer((HOST, PORT), BirthdayAppHandler)

    def _handle_sigterm(signum, frame):
        print("\nReceived SIGTERM, shutting down gracefully...")
        raise KeyboardInterrupt()

    signal.signal(signal.SIGTERM, _handle_sigterm)
    print(f"🎉 Birthday Club running at http://{HOST}:{PORT} (storage: {db.storage_label()})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.server_close()


if __name__ == "__main__":
    main()
