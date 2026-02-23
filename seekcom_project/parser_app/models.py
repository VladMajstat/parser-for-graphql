from django.db import models
from django.contrib.postgres.fields import ArrayField


class JobListing(models.Model):
    STATUS_CHOICES = [
        ("New", "New"),
        ("Processing", "Processing"),
        ("Done", "Done"),
        ("Error", "Error"),
    ]

    job_id = models.CharField(max_length=50, unique=True)
    title = models.CharField(max_length=500)
    company_name = models.CharField(max_length=255, null=True, blank=True)
    company_id = models.CharField(max_length=50, null=True, blank=True)
    url = models.URLField(max_length=1000)
    status = models.CharField(max_length=20, default="New", db_index=True, choices=STATUS_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.job_id} - {self.title}"


class JobDetail(models.Model):
    listing = models.OneToOneField(JobListing, on_delete=models.CASCADE, related_name="detail")

    job_id = models.CharField(max_length=50, db_index=True)
    source_zone = models.CharField(max_length=50, null=True, blank=True)
    title = models.CharField(max_length=500, null=True, blank=True)
    abstract = models.TextField(null=True, blank=True)
    content_html = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=50, null=True, blank=True)
    is_expired = models.BooleanField(null=True, blank=True)
    is_link_out = models.BooleanField(null=True, blank=True)
    is_verified = models.BooleanField(null=True, blank=True)
    phone_number = models.CharField(max_length=100, null=True, blank=True)
    share_link = models.URLField(max_length=1000, null=True, blank=True)

    listed_at = models.DateTimeField(null=True, blank=True)
    listed_at_label = models.CharField(max_length=50, null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    salary_label = models.CharField(max_length=200, null=True, blank=True)
    work_type_label = models.CharField(max_length=100, null=True, blank=True)
    work_type_ids = models.CharField(max_length=50, null=True, blank=True)
    work_arrangements = models.CharField(max_length=200, null=True, blank=True)

    location_label = models.CharField(max_length=255, null=True, blank=True)
    location_info = models.CharField(max_length=255, null=True, blank=True)
    gfj_location = models.CharField(max_length=255, null=True, blank=True)
    gfj_work_types = models.CharField(max_length=255, null=True, blank=True)
    seo_info = models.TextField(null=True, blank=True)

    company_name = models.CharField(max_length=255, null=True, blank=True)
    company_rating = models.FloatField(null=True, blank=True)
    company_location = models.CharField(max_length=255, null=True, blank=True)
    company_employees_count = models.CharField(max_length=100, null=True, blank=True)
    company_reviews_count = models.IntegerField(null=True, blank=True)
    company_views_count = models.IntegerField(null=True, blank=True)

    classifications = models.TextField(null=True, blank=True)
    contact_matches = models.TextField(null=True, blank=True)
    products = models.TextField(null=True, blank=True)
    badges = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.listing.job_id} - {self.company_name or 'Unknown'}"


class ScraperRun(models.Model):
    RUN_TYPES = [
        ("Listing", "Listing (Discovery)"),
        ("Detail", "Detail (Enrichment)"),
    ]
    run_type = models.CharField(max_length=50, choices=RUN_TYPES, verbose_name="Type")
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    attempt_count = models.IntegerField(default=0)
    discovered_count = models.IntegerField(default=0)
    enriched_count = models.IntegerField(default=0)
    error_count = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.run_type} - {self.start_time.strftime('%Y-%m-%d %H:%M')}"


class Category(models.Model):
    name = models.CharField(max_length=255, unique=True)
    classification_id = models.CharField(max_length=10, db_index=True)
    slug = models.CharField(max_length=255, db_index=True)


    def __str__(self):
        return self.name
