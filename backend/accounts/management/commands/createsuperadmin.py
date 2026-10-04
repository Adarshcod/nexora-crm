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

    def handle(self, *args, **options):
        email = options["email"]
        password = options["password"]
        if len(password) < 12:
            self.stderr.write(self.style.ERROR("Password must be at least 12 characters."))
            return
        if User.objects.filter(email=email).exists():
            self.stdout.write(self.style.WARNING(f"User {email} already exists. Skipping."))
            return

        User.objects.create_superuser(
            email=email,
            username=options["username"],
            password=password,
            first_name=options["first_name"],
            last_name=options["last_name"],
            role="superadmin",
        )
        self.stdout.write(self.style.SUCCESS(f"Superadmin {email} created successfully."))
