from django.apps import AppConfig


class LegislativoConfig(AppConfig):
    """Leitura das tabelas legislativas criadas pelo data-api (Alembic).

    Este app não possui pasta de migrations e seus models usam
    `managed = False`: o Django nunca cria, altera ou remove essas tabelas.
    """

    name = "legislativo"
    verbose_name = "Dados legislativos (somente leitura)"
    default_auto_field = "django.db.models.AutoField"
