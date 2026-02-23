"""Парсер списку вакансій: бере результати пошуку SEEK і зберігає базові дані в БД."""

from load_django import *  # noqa: F401,F403  # Ініціалізація Django оточення.
from parser_app.models import JobListing, Category  # Моделі для збереження вакансій і категорій.
import copy  # Глибоке копіювання словників параметрів.
import os
import time  # Затримки між запитами.
from pprint import pprint  # Зручний друк статистики.
import requests  # HTTP-запити до API SEEK.

BASE_URL = "https://www.seek.com.au/api/jobsearch/v5/search"  # Public endpoint пошуку вакансій.

PARAMS = {  # Мінімальні параметри запиту пошуку.
    "siteKey": "AU-Main",
    "sourcesystem": "houston",
    "page": "1",
    "classification": "1220",
    "source": "FE_HOME",
    "pageSize": "22",
    "include": "seodata,gptTargeting,relatedsearches",
    "locale": "en-AU",
}

COOKIES = os.getenv("SEEK_COOKIES", "")  # Cookie-рядок для запитів.

HEADERS = {  # Мінімальні заголовки.
    "accept": "application/json, text/plain, */*",
    "accept-language": "en-AU,en;q=0.9",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
    "cookie": COOKIES,
}


def get_listings(
    page: int = 1,
    classification_id: str | None = None,
    timeout: int = 30,
    delay_seconds: float = 0.0,
) -> dict:
    """Отримати JSON зі списком вакансій для сторінки page."""
    if delay_seconds:
        time.sleep(delay_seconds)
    params = copy.deepcopy(PARAMS)
    params["page"] = str(page)
    if classification_id:
        params["classification"] = str(classification_id)
    response = requests.get(
        BASE_URL,
        params=params,
        headers=HEADERS,
        timeout=timeout,
    )
    response.raise_for_status()
    return response.json()


def save_listings_all_pages(
    delay_seconds: float = 1.0,
    classification_id: str | None = None,
    max_pages: int | None = None,
) -> None:
    """Пройти всі сторінки категорії та зберегти вакансії у БД."""
    page = 1
    total_created = 0
    total_skipped = 0
    total_items = 0
    page_size = int(PARAMS.get("pageSize", "22"))
    while True:
        if max_pages is not None and page > max_pages:
            break
        data = get_listings(
            page=page,
            classification_id=classification_id,
            delay_seconds=delay_seconds,
        )
        items = data.get("data", [])
        if not items:
            break
        total_items += len(items)
        created = 0
        skipped = 0
        for item in items:
            try:
                job_id = item.get("id")
            except (AttributeError, KeyError, TypeError):
                job_id = None

            try:
                title = item.get("title")
            except (AttributeError, KeyError, TypeError):
                title = None

            if not job_id or not title:
                skipped += 1
                continue

            try:
                employer = item.get("employer") or {}
            except (AttributeError, KeyError, TypeError):
                employer = {}

            try:
                advertiser = item.get("advertiser") or {}
            except (AttributeError, KeyError, TypeError):
                advertiser = {}

            try:
                company_name = item.get("companyName")
            except (AttributeError, KeyError, TypeError):
                company_name = None

            if not company_name:
                try:
                    company_name = employer.get("name")
                except (AttributeError, KeyError, TypeError):
                    company_name = None

            if not company_name:
                try:
                    company_name = advertiser.get("description")
                except (AttributeError, KeyError, TypeError):
                    company_name = None

            try:
                company_id = employer.get("companyId")
            except (AttributeError, KeyError, TypeError):
                company_id = None

            if not company_id:
                try:
                    company_id = advertiser.get("id")
                except (AttributeError, KeyError, TypeError):
                    company_id = None

            try:
                url = f"https://www.seek.com.au/job/{job_id}"
            except (AttributeError, KeyError, TypeError):
                url = None

            data = {
                "job_id": job_id,
                "title": title,
                "company_name": company_name,
                "company_id": company_id,
                "url": url,
            }

            _, was_created = JobListing.objects.update_or_create(
                job_id=job_id,
                defaults=data,
            )
            if was_created:
                created += 1

        total_created += created
        total_skipped += skipped
        pprint({"created": created, "skipped": skipped, "page": page, "items": len(items)})
        if len(items) < page_size:
            break
        page += 1

    pprint(
        {
            "created": total_created,
            "skipped": total_skipped,
            "pages": page if total_items else 0,
            "items": total_items,
            "classification": classification_id,
        }
    )


def run_for_categories(delay_seconds: float = 1.0, max_pages: int | None = None) -> None:
    """Запустити парсинг для всіх категорій з БД."""
    categories = Category.objects.all().order_by("id")
    if not categories:
        pprint({"error": "no_categories"})
        return
    for category in categories:
        save_listings_all_pages(
            delay_seconds=delay_seconds,
            classification_id=category.classification_id,
            max_pages=max_pages,
        )


if __name__ == "__main__":
    run_for_categories(delay_seconds=1.0, max_pages=None)