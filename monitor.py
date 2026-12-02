
import time
import logging
import requests
from datetime import datetime
from ai_service import analyze_pending_incidents
from concurrent.futures import ThreadPoolExecutor
from apscheduler.schedulers.background import BackgroundScheduler

from config import Config
from database import get_db
from security import validate_public_url
from threading import Lock
logger = logging.getLogger(__name__)
active_checks = set()
active_checks_lock = Lock()

def check_website(url):
    start_time = time.perf_counter()

    result = {
        "status": "DOWN",
        "response_time": None,
        "status_code": None,
        "error": None
    }

    try:
        validate_public_url(url)

        with requests.get(
            url,
            timeout=Config.REQUEST_TIMEOUT,
            allow_redirects=False,
            stream=True,
            headers={"User-Agent": "SiteWatch/1.0"}
        ) as response:
            with requests.get(
                url,
                timeout=Config.REQUEST_TIMEOUT,
                allow_redirects=True,
                stream=True,
                headers={"User-Agent": "SiteWatch/1.0"}
            ) as response:

                response_time = round(
                    (time.perf_counter() - start_time) * 1000,
                    2
                )

            result["response_time"] = response_time
            result["status_code"] = response.status_code

            if 200 <= response.status_code < 400:

                if response_time > Config.SLOW_THRESHOLD_MS:
                    result["status"] = "SLOW"
                    result["error"] = (
                        f"Slow response: {response_time} ms"
                    )
                else:
                    result["status"] = "UP"

            else:
                result["error"] = (
                    f"HTTP {response.status_code}: "
                    f"{response.reason}"
                )
    except ValueError as error:
        result["error"] = str(error)
    except requests.exceptions.SSLError as error:

        message = str(error).lower()

        if "certificate has expired" in message:
            result["error"] = "SSL certificate expired"

        elif "self-signed" in message:
            result["error"] = "Self-signed SSL certificate"

        elif "hostname mismatch" in message:
            result["error"] = "SSL certificate hostname mismatch"

        else:
            result["error"] = "SSL certificate verification failed"

    except requests.exceptions.Timeout:
        result["error"] = "Request timed out"

    except requests.exceptions.ConnectionError:
        result["error"] = "Connection failed or DNS resolution error"

    except requests.exceptions.TooManyRedirects:
        result["error"] = "Too many redirects"

    except requests.exceptions.RequestException as e:
        result["error"] = f"Request failed: {type(e).__name__}"

    return result


def save_check(website_id, result):

    with get_db() as conn:

        website = conn.execute(
            "SELECT id FROM websites WHERE id = ?",
            (website_id,)
        ).fetchone()

        if not website:
            return

        conn.execute("""
            INSERT INTO checks (
                website_id,
                status,
                response_time,
                status_code,
                error
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            website_id,
            result["status"],
            result["response_time"],
            result["status_code"],
            result["error"]
        ))

        active_incident = conn.execute("""
            SELECT * FROM incidents
            WHERE website_id = ?
            AND resolved_at IS NULL
            ORDER BY id DESC
            LIMIT 1
        """, (website_id,)).fetchone()

        # Resolve an incident when the status changes.
        if active_incident:
            if active_incident["status"] != result["status"]:
                conn.execute("""
                    UPDATE incidents
                    SET resolved_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (active_incident["id"],))

                active_incident = None

        # Create a new incident only when necessary.
        if result["status"] in ("DOWN", "SLOW"):
            if not active_incident:
                conn.execute("""
                    INSERT INTO incidents (
                        website_id,
                        status,
                        error
                    )
                    VALUES (?, ?, ?)
                """, (
                    website_id,
                    result["status"],
                    result["error"]
                ))

                logger.warning(
                    "Website %s is %s: %s",
                    website_id,
                    result["status"],
                    result["error"]
                )


def monitor_website(website):

    result = check_website(website["url"])

    save_check(website["id"], result)

    logger.info(
        "%s | %s | %s ms",
        website["url"],
        result["status"],
        result["response_time"]
    )

    return result



def monitor_website(website):

    website_id = website["id"]

    with active_checks_lock:

        if website_id in active_checks:
            return {
                "status": "CHECKING",
                "message": "A check is already running"
            }

        active_checks.add(website_id)

    try:

        result = check_website(website["url"])

        save_check(website_id, result)

        logger.info(
            "%s | %s | %s ms",
            website["url"],
            result["status"],
            result["response_time"]
        )

        return result

    finally:

        with active_checks_lock:
            active_checks.discard(website_id)

def monitor_all_websites():

    with get_db() as conn:

        websites = conn.execute("""
            SELECT id, name, url
            FROM websites
        """).fetchall()

    for website in websites:

        try:
            monitor_website(website)

        except Exception:
            logger.exception(
                "Monitoring failed for %s",
                website["url"]
            )

def start_scheduler():

    scheduler = BackgroundScheduler()

    # Website health monitoring
    scheduler.add_job(
        monitor_all_websites,
        trigger="interval",
        seconds=Config.CHECK_INTERVAL,
        id="website_monitor",
        max_instances=1,
        coalesce=True,
        replace_existing=True
    )

    # Independent AI incident analysis
    scheduler.add_job(
        analyze_pending_incidents,
        trigger="interval",
        seconds=30,
        id="ai_incident_analysis",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
        next_run_time=datetime.now()
    )

    scheduler.start()

    logger.info("Monitoring scheduler started")
    logger.info("AI incident analysis scheduler started")

    return scheduler
