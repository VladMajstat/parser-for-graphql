import os
import sys
import django

# Add the Django project folder (contains manage.py and the inner package)
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "seekcom_project")))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "seekcom_project.settings")
django.setup()
