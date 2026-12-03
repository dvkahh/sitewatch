
import logging
import sqlite3
import atexit

from urllib.parse import urlparse
from flask import Flask, render_template, request, jsonify

from config import Config
from database import init_db, get_db
from monitor import monitor_website, start_scheduler
from security import validate_public_url

app = Flask(__name__)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

init_db()

# Restrict write operations in public demo mode
@app.before_request
def protect_demo():

    if (
        Config.DEMO_MODE
        and request.path.startswith("/api/")
        and request.method not in ("GET", "HEAD", "OPTIONS")
    ):
        return jsonify({
            "error": (
                "Public demo mode: modifying monitors "
                "and manual checks are disabled."
            )
        }), 403

# Populate public demo with predefined websites
def seed_demo_websites():

    if not Config.DEMO_MODE:
        return

    demo_websites = [
        ("Google", "https://www.google.com"),
        ("GitHub", "https://github.com"),
        ("Example", "https://example.com"),
        ("Slow Website", "https://httpbin.org/delay/4"),
        ("HTTP Failure", "https://httpbin.org/status/503"),
        ("SSL Certificate Test", "https://expired.badssl.com")
    ]

    with get_db() as conn:

        conn.executemany("""
            INSERT OR IGNORE INTO websites (name, url)
            VALUES (?, ?)
        """, demo_websites)


seed_demo_websites()


# Dashboard
@app.route("/")
def index():
    return render_template("index.html")


# Backend health check
@app.route("/api/health")
def health():
    return jsonify({
        "status": "healthy",
        "service": "SiteWatch"
    })


# Get all monitored websites
@app.route("/api/websites", methods=["GET"])
def get_websites():

    with get_db() as conn:

        websites = conn.execute("""
            SELECT
                w.*,
                c.status,
                c.response_time,
                c.status_code,
                c.error,
                c.checked_at
            FROM websites w
            LEFT JOIN checks c
                ON c.id = (
                    SELECT id FROM checks
                    WHERE website_id = w.id
                    ORDER BY id DESC
                    LIMIT 1
                )
            ORDER BY w.id DESC
        """).fetchall()

        result = []

        for website in websites:

            site = dict(website)

            stats = conn.execute("""
                SELECT
                    COUNT(*) AS total,
                    SUM(
                        CASE
                            WHEN status IN ('UP', 'SLOW')
                            THEN 1 ELSE 0
                        END
                    ) AS successful
                FROM checks
                WHERE website_id = ?
            """, (site["id"],)).fetchone()

            total = stats["total"]
            successful = stats["successful"] or 0

            site["uptime"] = (
                round(successful / total * 100, 2)
                if total > 0 else None
            )

            site["total_checks"] = total
            site["status"] = site["status"] or "PENDING"

            result.append(site)

    return jsonify(result)


# Add a new website
@app.route("/api/websites", methods=["POST"])
def add_website():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Invalid request body"
        }), 400

    url = data.get("url", "")
    name = data.get("name", "")

    if not isinstance(url, str) or not isinstance(name, str):
        return jsonify({
            "error": "Name and URL must be strings"
        }), 400

    url = url.strip()
    name = name.strip()

    if not url:
        return jsonify({
            "error": "Website URL is required"
        }), 400

    if "://" not in url:
        url = "https://" + url

    try:
        parsed = urlparse(url)

        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username
            or parsed.password
        ):
            raise ValueError("Invalid URL")

        # Validate port if provided
        _ = parsed.port

    except ValueError:
        return jsonify({
            "error": "Enter a valid HTTP or HTTPS URL"
        }), 400

    if not name:
        name = parsed.hostname

    # Validate URL for security
    try:
        validate_public_url(url)

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400

    try:

       with get_db() as conn:

        conn.execute("BEGIN IMMEDIATE")

        count = conn.execute(
            "SELECT COUNT(*) FROM websites"
        ).fetchone()[0]

        if count >= Config.MAX_WEBSITES:
            return jsonify({
                "error": (
                    f"Maximum {Config.MAX_WEBSITES} "
                    "websites allowed"
                )
            }), 400

        cursor = conn.execute("""
            INSERT INTO websites (name, url)
            VALUES (?, ?)
        """, (name, url))

        website_id = cursor.lastrowid

    except sqlite3.IntegrityError:
        return jsonify({
            "error": "Website is already being monitored"
        }), 409

    website = {
        "id": website_id,
        "name": name,
        "url": url
    }

    # Perform the first check immediately
    result = monitor_website(website)

    return jsonify({
        "message": "Website added successfully",
        "website": website,
        "check": result
    }), 201

# Delete a website
@app.route("/api/websites/<int:website_id>", methods=["DELETE"])
def delete_website(website_id):

    with get_db() as conn:

        cursor = conn.execute(
            "DELETE FROM websites WHERE id = ?",
            (website_id,)
        )

        if cursor.rowcount == 0:
            return jsonify({
                "error": "Website not found"
            }), 404

    return jsonify({
        "message": "Website removed successfully"
    })


# Get website response-time history
@app.route("/api/websites/<int:website_id>/history")
def get_history(website_id):

    limit = request.args.get("limit", 50, type=int)
    limit = max(1, min(limit, 500))

    with get_db() as conn:

        website = conn.execute(
            "SELECT id FROM websites WHERE id = ?",
            (website_id,)
        ).fetchone()

        if not website:
            return jsonify({
                "error": "Website not found"
            }), 404

        checks = conn.execute("""
            SELECT
                status,
                response_time,
                status_code,
                error,
                checked_at
            FROM checks
            WHERE website_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (website_id, limit)).fetchall()

    return jsonify([
        dict(check) for check in reversed(checks)
    ])


# Retrieve incidents
@app.route("/api/incidents")
def get_incidents():

    with get_db() as conn:

        incidents = conn.execute("""
            SELECT
                i.*,
                w.name AS website_name,
                w.url AS website_url
            FROM incidents i
            JOIN websites w
                ON i.website_id = w.id
            ORDER BY i.id DESC
            LIMIT 100
        """).fetchall()

    return jsonify([
        dict(incident) for incident in incidents
    ])


# Manual website check
@app.route(
    "/api/websites/<int:website_id>/check",
    methods=["POST"]
)
def manual_check(website_id):

    with get_db() as conn:

        website = conn.execute(
            "SELECT * FROM websites WHERE id = ?",
            (website_id,)
        ).fetchone()

    if not website:
        return jsonify({
            "error": "Website not found"
        }), 404

    result = monitor_website(dict(website))

    return jsonify(result)


# Start application
if __name__ == "__main__":

    scheduler = start_scheduler()

    atexit.register(
        lambda: scheduler.shutdown(wait=False)
    )

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )
