from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

User = get_user_model()


class Command(BaseCommand):
    help = "Create the default superadmin user if it does not exist"

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--username", default="superadmin")
        parser.add_argument("--password", required=True)
        parser.add_argument("--first-name", default="Super")
        parser.add_argument("--last-name", default="Admin")
        parser.add_argument("--company", required=True)
        parser.add_argument("--workspace-slug", required=True)

    def handle(self, *args, **options):
        email = options["email"]
        password = options["password"]
        if len(password) < 12:
            self.stderr.write(self.style.ERROR("Password must be at least 12 characters."))
            return
        if User.objects.filter(email=email).exists():
            self.stdout.write(self.style.WARNING(f"User {email} already exists. Skipping."))
            return

        from core.models import Organization, Plan, Subscription

        plan, _ = Plan.objects.get_or_create(
            slug="self-hosted",
            defaults={
                "name": "Self-hosted",
                "max_users": 1000,
                "max_leads": 1000000,
                "monthly_messages": 1000000,
                "storage_mb": 102400,
                "is_public": False,
            },
        )
        organization, _ = Organization.objects.get_or_create(
            slug=options["workspace_slug"],
            defaults={"name": options["company"], "plan": plan, "status": "active"},
        )
        Subscription.objects.get_or_create(
            organization=organization, defaults={"status": "active"}
        )
        User.objects.create_superuser(
            email=email,
            username=options["username"],
            password=password,
            first_name=options["first_name"],
            last_name=options["last_name"],
            role="superadmin",
            organization=organization,
        )
        self.stdout.write(self.style.SUCCESS(f"Superadmin {email} created successfully."))
