import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import db
import app


class handler(app.BirthdayAppHandler):
    def _ensure_db(self):
        if db.is_postgres():
            db.init_db()
        elif not os.path.exists(db.DB_PATH):
            db.init_db()

    def do_GET(self):
        self._ensure_db()
        super().do_GET()

    def do_POST(self):
        self._ensure_db()
        super().do_POST()

    def do_PUT(self):
        self._ensure_db()
        super().do_PUT()

    def do_DELETE(self):
        self._ensure_db()
        super().do_DELETE()
