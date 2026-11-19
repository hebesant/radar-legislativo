"""Aplica migrations Django com a conta proprietária e protege seu histórico."""

from django.core.management import BaseCommand, CommandError, call_command
from django.db import connection, transaction


class Command(BaseCommand):
    help = "Aplica migrations em radar_app e restringe o histórico à leitura da API."

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_user, current_schema()")
            if cursor.fetchone() != ("radar_django_migracao", "radar_app"):
                raise CommandError(
                    "Use radar_django_migracao com radar_app como schema principal."
                )
        call_command(
            "migrate", interactive=False, stdout=self.stdout, stderr=self.stderr
        )
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(
                "REVOKE ALL ON TABLE radar_app.django_migrations FROM radar_api"
            )
            cursor.execute(
                "GRANT SELECT ON TABLE radar_app.django_migrations TO radar_api"
            )
        self.stdout.write(
            self.style.SUCCESS("Histórico Django protegido contra escrita da API.")
        )
