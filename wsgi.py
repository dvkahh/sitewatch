
import atexit

from app import app
from monitor import start_scheduler


# Start background monitoring for cloud deployment
scheduler = start_scheduler()


@atexit.register
def shutdown_scheduler():

    if scheduler.running:
        scheduler.shutdown(wait=False)
