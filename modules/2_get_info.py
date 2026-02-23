"""Парсер деталей вакансій: отримує детальні дані SEEK та зберігає їх у БД."""

from load_django import *  # noqa: F401,F403  # Ініціалізація Django оточення.
from parser_app.models import JobDetail, JobListing  # Моделі для деталей і списку.
from pprint import pprint  # Зручний друк результатів.
import html  # Розкодування HTML-сутностей.
import re  # Регулярні вирази для чистки тексту.
import requests  # HTTP-запити до GraphQL.
import time  # Затримки між запитами.
from django.utils.dateparse import parse_datetime  # Парсинг ISO-дат.

DETAIL_URL = "https://www.seek.com.au/graphql"  # GraphQL endpoint деталей вакансій.

GRAPHQL_QUERY = (  # Тіло GraphQL запиту на деталі вакансії.
    "query jobDetails($jobId: ID!, $jobDetailsViewedCorrelationId: String!, $sessionId: String!, "
    "$zone: Zone!, $locale: Locale!, $languageCode: LanguageCodeIso!, $countryCode: CountryCodeIso2!, "
    "$timezone: Timezone!, $visitorId: UUID!, $isAuthenticated: Boolean!, $enableJdvBadge: Boolean!) {"
    "  jobDetails("
    "    id: $jobId"
    "    tracking: {channel: \"WEB\", jobDetailsViewedCorrelationId: $jobDetailsViewedCorrelationId, sessionId: $sessionId}"
    "  ) {"
    "    ...job"
    "    insights @include(if: $isAuthenticated) {"
    "      ... on ApplicantCount {"
    "        volumeLabel(locale: $locale)"
    "        count"
    "        __typename"
    "      }"
    "      __typename"
    "    }"
    "    learningInsights(platform: WEB, zone: $zone, locale: $locale) {"
    "      analytics"
    "      content"
    "      __typename"
    "    }"
    "    gfjInfo {"
    "      location {"
    "        countryCode"
    "        country(locale: $locale)"
    "        suburb(locale: $locale)"
    "        region(locale: $locale)"
    "        state(locale: $locale)"
    "        postcode"
    "        __typename"
    "      }"
    "      workTypes {"
    "        label"
    "        __typename"
    "      }"
    "      company {"
    "        url(locale: $locale, zone: $zone)"
    "        __typename"
    "      }"
    "      __typename"
    "    }"
    "    workArrangements(visitorId: $visitorId, channel: \"JDV\", platform: WEB) {"
    "      arrangements {"
    "        type"
    "        label(locale: $locale)"
    "        __typename"
    "      }"
    "      label(locale: $locale)"
    "      __typename"
    "    }"
    "    seoInfo {"
    "      normalisedRoleTitle"
    "      workType"
    "      classification"
    "      subClassification"
    "      where(zone: $zone)"
    "      broaderLocationName(locale: $locale)"
    "      normalisedOrganisationName"
    "      __typename"
    "    }"
    "    __typename"
    "  }"
    "}"
    "fragment badges on JobDetails {"
    "  badges(visitorId: $visitorId, platform: WEB, locale: $locale) @include(if: $enableJdvBadge) {"
    "    badges {"
    "      badge"
    "      displayText(locale: $locale)"
    "      ... on JobDetailsInteractiveBadge {"
    "        message(locale: $locale, zone: $zone)"
    "        __typename"
    "      }"
    "      ... on JobDetailsResponsiveHirerBadge {"
    "        message(locale: $locale, zone: $zone)"
    "        badgeScore"
    "        __typename"
    "      }"
    "      __typename"
    "    }"
    "    __typename"
    "  }"
    "  __typename"
    "}"
    "fragment job on JobDetails {"
    "  job {"
    "    sourceZone"
    "    tracking {"
    "      adProductType"
    "      classificationInfo {"
    "        classificationId"
    "        classification"
    "        subClassificationId"
    "        subClassification"
    "        __typename"
    "      }"
    "      hasRoleRequirements"
    "      isPrivateAdvertiser"
    "      locationInfo {"
    "        area"
    "        location"
    "        locationIds"
    "        __typename"
    "      }"
    "      workTypeIds"
    "      postedTime"
    "      __typename"
    "    }"
    "    id"
    "    title"
    "    phoneNumber"
    "    isExpired"
    "    expiresAt {"
    "      dateTimeUtc"
    "      __typename"
    "    }"
    "    isLinkOut"
    "    contactMatches {"
    "      type"
    "      value"
    "      __typename"
    "    }"
    "    isVerified"
    "    abstract"
    "    content(platform: WEB)"
    "    status"
    "    listedAt {"
    "      label(context: JOB_POSTED, length: SHORT, timezone: $timezone, locale: $locale)"
    "      dateTimeUtc"
    "      __typename"
    "    }"
    "    salary {"
    "      currencyLabel(zone: $zone)"
    "      label"
    "      __typename"
    "    }"
    "    shareLink(platform: WEB, zone: $zone, locale: $locale)"
    "    workTypes {"
    "      label(locale: $locale)"
    "      __typename"
    "    }"
    "    advertiser {"
    "      id"
    "      name(locale: $locale)"
    "      isVerified"
    "      registrationDate {"
    "        dateTimeUtc"
    "        __typename"
    "      }"
    "      __typename"
    "    }"
    "    location {"
    "      label(locale: $locale, type: LONG)"
    "      __typename"
    "    }"
    "    classifications {"
    "      label(languageCode: $languageCode)"
    "      __typename"
    "    }"
    "    products {"
    "      branding {"
    "        id"
    "        cover {"
    "          url"
    "          __typename"
    "        }"
    "        thumbnailCover: cover(isThumbnail: true) {"
    "          url"
    "          __typename"
    "        }"
    "        logo {"
    "          url"
    "          __typename"
    "        }"
    "        __typename"
    "      }"
    "      bullets"
    "      questionnaire {"
    "        questions"
    "        __typename"
    "      }"
    "      video {"
    "        url"
    "        position"
    "        __typename"
    "      }"
    "      __typename"
    "    }"
    "    __typename"
    "  }"
    "  ...badges"
    "  companyProfile(zone: $zone) {"
    "    id"
    "    name"
    "    companyNameSlug"
    "    shouldDisplayReviews"
    "    branding {"
    "      logo"
    "      __typename"
    "    }"
    "    overview {"
    "      description {"
    "        paragraphs"
    "        __typename"
    "      }"
    "      industry"
    "      size {"
    "        description"
    "        __typename"
    "      }"
    "      website {"
    "        url"
    "        __typename"
    "      }"
    "      __typename"
    "    }"
    "    reviewsSummary {"
    "      overallRating {"
    "        numberOfReviews {"
    "          value"
    "          __typename"
    "        }"
    "        value"
    "        __typename"
    "      }"
    "      __typename"
    "    }"
    "    perksAndBenefits {"
    "      title"
    "      __typename"
    "    }"
    "    __typename"
    "  }"
    "  companySearchUrl(zone: $zone, languageCode: $languageCode)"
    "  companyTags {"
    "    key(languageCode: $languageCode)"
    "    value"
    "    __typename"
    "  }"
    "  restrictedApplication(countryCode: $countryCode) {"
    "    label(locale: $locale)"
    "    __typename"
    "  }"
    "  sourcr {"
    "    image"
    "    imageMobile"
    "    link"
    "    __typename"
    "  }"
    "  __typename"
    "}"
)

GRAPHQL_STATIC_VARIABLES = {  # Статичні змінні GraphQL-запиту.
    "jobDetailsViewedCorrelationId": "15fa5558-812b-4d81-8c72-aaa467a7f9f6",
    "sessionId": "a2e17870-f5d0-4af9-b96a-6e781630c5c6",
    "zone": "anz-1",
    "locale": "en-AU",
    "languageCode": "en",
    "countryCode": "AU",
    "timezone": "Europe/Kyiv",
    "visitorId": "f6ea8a0c-e388-47f9-9ff9-c2bd4f3ffc6a",
    "isAuthenticated": True,
    "enableJdvBadge": True,
}


def _get_cookie_value(cookie_header: str, key: str) -> str | None:
    if not cookie_header:
        return None
    for part in cookie_header.split(";"):
        part = part.strip()
        if part.startswith(f"{key}="):
            return part.split("=", 1)[1] or None
    return None


COOKIES = os.getenv("SEEK_COOKIES", "")

HEADERS = {  # Заголовки HTTP для GraphQL.
    "accept": "*/*",
    "accept-language": "en-US,en;q=0.9",
    "content-type": "application/json",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36",
}
if COOKIES:
    HEADERS["cookie"] = COOKIES
    session_id = _get_cookie_value(COOKIES, "JobseekerSessionId")
    visitor_id = _get_cookie_value(COOKIES, "JobseekerVisitorId")
    if session_id:
        HEADERS["x-seek-ec-sessionid"] = session_id
    if visitor_id:
        HEADERS["x-seek-ec-visitorid"] = visitor_id


def fetch_job_detail(listing: JobListing, timeout: int = 30) -> dict:
    """Отримати JSON деталей для конкретної вакансії."""
    if not listing:
        raise ValueError("listing is required.")  # Перевірка вхідного об'єкта.
    job_id = listing.job_id  # ID вакансії.
    if not job_id:
        raise ValueError("job_id is empty. Provide a valid job_id.")  # Перевірка ID.

    try:
        headers = dict(HEADERS)  # Копія заголовків.
    except (TypeError, ValueError):
        headers = {}

    payload = {  # Тіло GraphQL запиту.
        "operationName": "jobDetails",
        "query": GRAPHQL_QUERY,
        "variables": {**GRAPHQL_STATIC_VARIABLES, "jobId": str(job_id)},
    }
    response = requests.post(
        DETAIL_URL,
        headers=headers or None,
        json=payload,
        timeout=timeout,
    )  # Виконуємо GraphQL запит.
    if response.status_code != 200:
        return {
            "error": "http_error",
            "job_id": job_id,
            "status": response.status_code,
            "url": response.url,
            "body": response.text[:500],
        }  # Повертаємо інформацію про HTTP-помилку.
    content_type = response.headers.get("content-type") or ""
    if "application/json" not in content_type:
        return {
            "error": "non_json",
            "job_id": job_id,
            "status": response.status_code,
            "content_type": content_type,
            "body": response.text[:500],
        }  # Захист від не-JSON відповіді.
    try:
        return response.json()  # Парсимо JSON.
    except (ValueError, TypeError):
        return {
            "error": "json_decode",
            "job_id": job_id,
            "status": response.status_code,
            "body": response.text[:500],
        }  # Помилка парсингу JSON.


def build_sections(job: dict, job_details: dict) -> list[dict]:
    """Побудувати секції опису вакансії з очищеним текстом."""
    sections: list[dict] = []  # Результуючі секції.

    try:
        abstract = job.get("abstract")  # Короткий опис.
    except (AttributeError, KeyError, TypeError):
        abstract = None
    if abstract:
        sections.append({"title": "summary", "items": [clean_text(abstract)]})

    try:
        products = job.get("products") or {}  # Блок продуктів.
    except (AttributeError, KeyError, TypeError):
        products = {}

    try:
        bullets = products.get("bullets") or []  # Булети.
    except (AttributeError, KeyError, TypeError):
        bullets = []
    if bullets:
        cleaned = [clean_text(item) for item in bullets if clean_text(item)]  # Чистимо.
        if cleaned:
            sections.append({"title": "bullets", "items": cleaned})

    try:
        questionnaire = products.get("questionnaire") or {}  # Питання.
    except (AttributeError, KeyError, TypeError):
        questionnaire = {}

    try:
        questions = questionnaire.get("questions") or []  # Список питань.
    except (AttributeError, KeyError, TypeError):
        questions = []
    if questions:
        cleaned = [clean_text(item) for item in questions if clean_text(item)]  # Чистимо.
        if cleaned:
            sections.append({"title": "questions", "items": cleaned})

    try:
        content_html = job.get("content")  # HTML-опис.
    except (AttributeError, KeyError, TypeError):
        content_html = None
    if content_html:
        sections.append({"title": "description", "items": [clean_html_text(content_html)]})

    try:
        insights = job_details.get("insights") or []  # Інсайти.
    except (AttributeError, KeyError, TypeError):
        insights = []
    if insights:
        items = []
        for item in insights:
            try:
                label = item.get("volumeLabel")  # Назва метрики.
            except (AttributeError, KeyError, TypeError):
                label = None
            try:
                count = item.get("count")  # Значення метрики.
            except (AttributeError, KeyError, TypeError):
                count = None
            if label and count is not None:
                items.append(f"{label}: {count}")
        if items:
            sections.append({"title": "insights", "items": items})

    return sections  # Повертаємо секції.


def clean_html_text(value: str | None) -> str | None:
    """Очистити HTML-текст від тегів і зайвих пробілів."""
    if not value:
        return None
    try:
        text = re.sub(r"<[^>]+>", " ", value)  # Видаляємо теги.
        text = html.unescape(text)  # Декодуємо HTML-сутності.
        text = re.sub(r"\s+", " ", text).strip()  # Нормалізуємо пробіли.
        return text or None
    except (TypeError, AttributeError):
        return None


def clean_text(value: str | None) -> str | None:
    """Очистити звичайний текст від HTML-сутностей і зайвих пробілів."""
    if not value:
        return None
    try:
        text = html.unescape(value)  # Декодуємо HTML-сутності.
        text = re.sub(r"\s+", " ", text).strip()  # Нормалізуємо пробіли.
        return text or None
    except (TypeError, AttributeError):
        return None


def parse_job_detail(payload: dict) -> dict:
    """Розпарсити відповідь GraphQL у плоску структуру для БД."""
    try:
        job_details = payload.get("data") or {}
    except (AttributeError, KeyError, TypeError):
        job_details = {}

    try:
        job_details = job_details.get("jobDetails") or {}
    except (AttributeError, KeyError, TypeError):
        job_details = {}

    try:
        job = job_details.get("job") or {}
    except (AttributeError, KeyError, TypeError):
        job = {}

    try:
        advertiser = job.get("advertiser") or {}
    except (AttributeError, KeyError, TypeError):
        advertiser = {}

    try:
        tracking = job.get("tracking") or {}
    except (AttributeError, KeyError, TypeError):
        tracking = {}

    try:
        listed_at = job.get("listedAt") or {}
    except (AttributeError, KeyError, TypeError):
        listed_at = {}

    try:
        expires_at = job.get("expiresAt") or {}
    except (AttributeError, KeyError, TypeError):
        expires_at = {}

    try:
        salary = job.get("salary") or {}
    except (AttributeError, KeyError, TypeError):
        salary = {}

    try:
        work_types = job.get("workTypes") or []
    except (AttributeError, KeyError, TypeError):
        work_types = []

    try:
        location = job.get("location") or {}
    except (AttributeError, KeyError, TypeError):
        location = {}

    try:
        gfj_info = job_details.get("gfjInfo") or {}
    except (AttributeError, KeyError, TypeError):
        gfj_info = {}

    try:
        job_id = job.get("id")  # ID вакансії.
    except (AttributeError, KeyError, TypeError):
        job_id = None

    try:
        listed_at_value = listed_at.get("dateTimeUtc")  # Дата публікації.
    except (AttributeError, KeyError, TypeError):
        listed_at_value = None

    try:
        expires_at_value = expires_at.get("dateTimeUtc")  # Дата завершення.
    except (AttributeError, KeyError, TypeError):
        expires_at_value = None

    parsed = {  # Базовий словник з полями для БД.
        "job_id": job_id,
        "source_zone": None,
        "title": None,
        "abstract": None,
        "content_html": None,
        "status": None,
        "is_expired": None,
        "is_link_out": None,
        "is_verified": None,
        "phone_number": None,
        "share_link": None,
        "listed_at": parse_datetime(listed_at_value) if listed_at_value else None,
        "listed_at_label": None,
        "expires_at": parse_datetime(expires_at_value) if expires_at_value else None,
        "salary_label": None,
        "work_type_label": None,
        "work_type_ids": None,
        "work_arrangements": None,
        "location_label": None,
        "location_info": None,
        "gfj_location": None,
        "gfj_work_types": None,
        "seo_info": None,
        "company_name": None,
        "company_rating": None,
        "company_location": None,
        "company_employees_count": None,
        "company_reviews_count": None,
        "company_views_count": None,
        "classifications": None,
        "contact_matches": None,
        "products": None,
        "badges": None,
        "sections": None,
    }

    try:
        parsed["source_zone"] = job.get("sourceZone")
    except (AttributeError, KeyError, TypeError):
        parsed["source_zone"] = None

    try:
        parsed["title"] = job.get("title")
    except (AttributeError, KeyError, TypeError):
        parsed["title"] = None

    try:
        parsed["abstract"] = job.get("abstract")
    except (AttributeError, KeyError, TypeError):
        parsed["abstract"] = None

    try:
        parsed["content_html"] = clean_html_text(job.get("content"))
    except (AttributeError, KeyError, TypeError):
        parsed["content_html"] = None

    try:
        parsed["status"] = job.get("status")
    except (AttributeError, KeyError, TypeError):
        parsed["status"] = None

    try:
        parsed["is_expired"] = job.get("isExpired")
    except (AttributeError, KeyError, TypeError):
        parsed["is_expired"] = None

    try:
        parsed["is_link_out"] = job.get("isLinkOut")
    except (AttributeError, KeyError, TypeError):
        parsed["is_link_out"] = None

    try:
        parsed["is_verified"] = job.get("isVerified")
    except (AttributeError, KeyError, TypeError):
        parsed["is_verified"] = None

    try:
        parsed["phone_number"] = job.get("phoneNumber")
    except (AttributeError, KeyError, TypeError):
        parsed["phone_number"] = None

    try:
        parsed["share_link"] = job.get("shareLink")
    except (AttributeError, KeyError, TypeError):
        parsed["share_link"] = None

    try:
        parsed["listed_at_label"] = listed_at.get("label")
    except (AttributeError, KeyError, TypeError):
        parsed["listed_at_label"] = None

    try:
        parsed["salary_label"] = clean_text(salary.get("label"))
    except (AttributeError, KeyError, TypeError):
        parsed["salary_label"] = None

    try:
        if isinstance(work_types, list):
            labels = [item.get("label") for item in work_types if isinstance(item, dict)]
            labels = [label for label in labels if label]
            parsed["work_type_label"] = ", ".join(labels) if labels else None
        elif isinstance(work_types, dict):
            parsed["work_type_label"] = work_types.get("label")
        else:
            parsed["work_type_label"] = None
    except (AttributeError, KeyError, TypeError):
        parsed["work_type_label"] = None

    try:
        parsed["work_type_ids"] = tracking.get("workTypeIds")
    except (AttributeError, KeyError, TypeError):
        parsed["work_type_ids"] = None

    try:
        work_arrangements = job_details.get("workArrangements") or {}
    except (AttributeError, KeyError, TypeError):
        work_arrangements = {}

    try:
        arrangements = work_arrangements.get("arrangements") or []
    except (AttributeError, KeyError, TypeError):
        arrangements = []

    try:
        labels = [item.get("label") for item in arrangements if item.get("label")]
        parsed["work_arrangements"] = ", ".join(labels) if labels else None
    except (AttributeError, KeyError, TypeError):
        parsed["work_arrangements"] = None

    try:
        parsed["location_label"] = location.get("label")
    except (AttributeError, KeyError, TypeError):
        parsed["location_label"] = None

    try:
        location_info = tracking.get("locationInfo") or {}
    except (AttributeError, KeyError, TypeError):
        location_info = {}

    try:
        parsed["location_info"] = clean_text(location_info.get("location"))
    except (AttributeError, KeyError, TypeError):
        parsed["location_info"] = None

    try:
        gfj_location = gfj_info.get("location") or {}
    except (AttributeError, KeyError, TypeError):
        gfj_location = {}

    try:
        parts = [
            gfj_location.get("suburb"),
            gfj_location.get("state"),
            gfj_location.get("postcode"),
            gfj_location.get("country"),
        ]
        parts = [p for p in parts if p]
        parsed["gfj_location"] = ", ".join(parts) if parts else None
    except (AttributeError, KeyError, TypeError):
        parsed["gfj_location"] = None

    try:
        gfj_work_types = gfj_info.get("workTypes") or []
    except (AttributeError, KeyError, TypeError):
        gfj_work_types = []

    def _flatten_labels(values) -> list[str]:
        flat: list[str] = []
        if values is None:
            return flat
        if isinstance(values, list):
            for item in values:
                if isinstance(item, list):
                    flat.extend([str(x) for x in item if x])
                elif isinstance(item, dict):
                    inner = item.get("label")
                    flat.extend(_flatten_labels(inner))
                elif item:
                    flat.append(str(item))
            return flat
        if isinstance(values, dict):
            inner = values.get("label")
            return _flatten_labels(inner)
        if values:
            return [str(values)]
        return flat

    labels: list[str] = []
    if isinstance(gfj_work_types, list):
        labels = _flatten_labels(gfj_work_types)
    elif isinstance(gfj_work_types, dict):
        labels = _flatten_labels(gfj_work_types)
    parsed["gfj_work_types"] = ", ".join(labels) if labels else None

    try:
        seo = job_details.get("seoInfo") or {}
    except (AttributeError, KeyError, TypeError):
        seo = {}
    try:
        seo_parts = [
            seo.get("normalisedRoleTitle"),
            seo.get("broaderLocationName"),
            seo.get("where"),
        ]
        seo_parts = [p for p in seo_parts if p]
        parsed["seo_info"] = clean_text(" | ".join(seo_parts)) if seo_parts else None
    except (AttributeError, KeyError, TypeError):
        parsed["seo_info"] = None

    try:
        parsed["company_name"] = advertiser.get("name")
    except (AttributeError, KeyError, TypeError):
        parsed["company_name"] = None

    try:
        parsed["company_location"] = clean_text(location.get("label"))
    except (AttributeError, KeyError, TypeError):
        parsed["company_location"] = None

    try:
        company_profile = job_details.get("companyProfile") or {}
    except (AttributeError, KeyError, TypeError):
        company_profile = {}

    try:
        reviews_summary = company_profile.get("reviewsSummary") or {}
    except (AttributeError, KeyError, TypeError):
        reviews_summary = {}

    try:
        overall = reviews_summary.get("overallRating") or {}
    except (AttributeError, KeyError, TypeError):
        overall = {}

    try:
        parsed["company_rating"] = overall.get("value")
    except (AttributeError, KeyError, TypeError):
        parsed["company_rating"] = None

    try:
        num_reviews = overall.get("numberOfReviews") or {}
    except (AttributeError, KeyError, TypeError):
        num_reviews = {}

    try:
        parsed["company_reviews_count"] = num_reviews.get("value")
    except (AttributeError, KeyError, TypeError):
        parsed["company_reviews_count"] = None

    try:
        overview = company_profile.get("overview") or {}
    except (AttributeError, KeyError, TypeError):
        overview = {}

    try:
        size = overview.get("size") or {}
    except (AttributeError, KeyError, TypeError):
        size = {}

    try:
        parsed["company_employees_count"] = clean_text(size.get("description"))
    except (AttributeError, KeyError, TypeError):
        parsed["company_employees_count"] = None

    try:
        insights = job_details.get("insights") or []
    except (AttributeError, KeyError, TypeError):
        insights = []
    try:
        parsed["company_views_count"] = insights[0].get("count") if insights else None
    except (AttributeError, KeyError, TypeError, IndexError):
        parsed["company_views_count"] = None

    try:
        classifications = job.get("classifications") or []
    except (AttributeError, KeyError, TypeError):
        classifications = []
    try:
        class_labels = [c.get("label") for c in classifications if c.get("label")]
        parsed["classifications"] = clean_text(", ".join(class_labels)) if class_labels else None
    except (AttributeError, KeyError, TypeError):
        parsed["classifications"] = None

    try:
        contacts = job.get("contactMatches") or []
    except (AttributeError, KeyError, TypeError):
        contacts = []
    try:
        contact_values = [c.get("value") for c in contacts if c.get("value")]
        parsed["contact_matches"] = clean_text(", ".join(contact_values)) if contact_values else None
    except (AttributeError, KeyError, TypeError):
        parsed["contact_matches"] = None

    if not parsed.get("phone_number"):
        phone_value = None
        for item in contacts:
            try:
                if item.get("type") == "Phone" and item.get("value"):
                    phone_value = item.get("value")
                    break
            except (AttributeError, KeyError, TypeError):
                continue
        if phone_value:
            parsed["phone_number"] = phone_value

    try:
        products = job.get("products") or {}
    except (AttributeError, KeyError, TypeError):
        products = {}
    try:
        bullets = products.get("bullets") or []
    except (AttributeError, KeyError, TypeError):
        bullets = []
    try:
        parsed["products"] = clean_text(", ".join(bullets)) if bullets else None
    except (AttributeError, KeyError, TypeError):
        parsed["products"] = None

    try:
        badges = job_details.get("badges") or {}
    except (AttributeError, KeyError, TypeError):
        badges = {}
    try:
        badge_items = badges.get("badges") or []
    except (AttributeError, KeyError, TypeError):
        badge_items = []
    try:
        badge_texts = [b.get("displayText") for b in badge_items if b.get("displayText")]
        parsed["badges"] = clean_text(", ".join(badge_texts)) if badge_texts else None
    except (AttributeError, KeyError, TypeError):
        parsed["badges"] = None

    return parsed  # Повертаємо сформований словник.


def save_details_to_db(
    limit: int | None = None,
    delay_seconds: float = 0.5,
    only_missing: bool = True,
) -> None:
    """Зберегти деталі по вакансіях у БД."""
    if only_missing:
        queryset = JobListing.objects.filter(detail__isnull=True).order_by("id")  # Лише без деталей.
    else:
        queryset = JobListing.objects.all().order_by("id")  # Усі вакансії.
    if limit:
        queryset = queryset[:limit]  # Обмеження по кількості.

    created = 0  # Лічильник створених.
    skipped = 0  # Лічильник пропущених.
    for listing in queryset:  # Обхід вакансій.
        payload = fetch_job_detail(listing)  # Отримуємо деталі.
        if payload.get("error"):
            pprint(payload)  # Лог помилки.
            skipped += 1
            if delay_seconds:
                time.sleep(delay_seconds)
            continue
        parsed = parse_job_detail(payload)  # Парсинг payload.
        if not parsed.get("job_id"):
            skipped += 1
            if delay_seconds:
                time.sleep(delay_seconds)
            continue

        allowed_fields = {  # Білий список полів для БД.
            "job_id",
            "source_zone",
            "title",
            "abstract",
            "content_html",
            "status",
            "is_expired",
            "is_link_out",
            "is_verified",
            "phone_number",
            "share_link",
            "listed_at",
            "listed_at_label",
            "expires_at",
            "salary_label",
            "work_type_label",
            "work_type_ids",
            "work_arrangements",
            "location_label",
            "location_info",
            "gfj_location",
            "gfj_work_types",
            "seo_info",
            "company_name",
            "company_rating",
            "company_location",
            "company_employees_count",
            "company_reviews_count",
            "company_views_count",
            "classifications",
            "contact_matches",
            "products",
            "badges",
        }
        clean_parsed = {k: v for k, v in parsed.items() if k in allowed_fields}  # Фільтр полів.
        JobDetail.objects.update_or_create(
            listing=listing,
            defaults=clean_parsed,
        )  # Оновлення або створення у БД.
        created += 1
        if delay_seconds:
            time.sleep(delay_seconds)  # Пауза між запитами.

    pprint({"created": created, "skipped": skipped, "limit": limit})  # Підсумок.


if __name__ == "__main__":
    save_details_to_db(limit=None, delay_seconds=0.5, only_missing=True)  # Запуск скрипта.
