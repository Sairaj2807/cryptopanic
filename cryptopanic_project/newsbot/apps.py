# newsbot/apps.py
from django.apps import AppConfig
from django.conf import settings
import os

class NewsbotConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'newsbot'
    scheduler = None

    def ready(self):
        """
        Start APScheduler once per process.
        Prevent double start under Django autoreload by checking RUN_MAIN.
        """
        if os.environ.get("RUN_MAIN") == "true":
            # Prevent duplicate scheduler on code reload
            return

        if getattr(self.__class__, "scheduler", None) is not None:
            return

        from apscheduler.schedulers.background import BackgroundScheduler
        from .tasks import check_and_send_news

        scheduler = BackgroundScheduler(timezone=getattr(settings, "TIME_ZONE", "UTC"))
        # every 3 minutes
        scheduler.add_job(check_and_send_news, 'interval', minutes=10, id="cryptopanic_job", replace_existing=True)
        scheduler.start()

        self.__class__.scheduler = scheduler
