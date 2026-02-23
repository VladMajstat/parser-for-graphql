import os
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "seekcom_project.settings")

import django  # noqa: E402

django.setup()

from django.db import transaction  # noqa: E402
from parser_app.models import Category  # noqa: E402


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    path = root / "categories.txt"
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    rows = []
    for line in lines:
        line = line.strip()
        if not line or "=" not in line:
            continue
        name, right = line.split("=", 1)
        name = name.strip()
        right = right.strip()
        parts = [p.strip() for p in right.split("or")]
        classification_id = parts[0] if parts else ""
        slug = parts[1] if len(parts) > 1 else ""
        if not classification_id:
            continue
        rows.append((name, classification_id, slug))

    created = 0
    updated = 0
    with transaction.atomic():
        for name, classification_id, slug in rows:
            _, was_created = Category.objects.update_or_create(
                name=name,
                defaults={"classification_id": classification_id, "slug": slug},
            )
            if was_created:
                created += 1
            else:
                updated += 1

    print(f"created={created} updated={updated}")


if __name__ == "__main__":
    main()
