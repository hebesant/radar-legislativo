import pytest
from django.apps import apps
from rest_framework.test import APIClient


@pytest.fixture(scope="session")
def _tabelas_legislativas_gerenciadas():
    """Nos testes, permite ao Django criar as tabelas do app legislativo.

    Em execução normal elas são `managed = False` e pertencem ao Alembic.
    """
    for modelo in apps.get_app_config("legislativo").get_models():
        modelo._meta.managed = True


@pytest.fixture(scope="session")
def django_db_setup(_tabelas_legislativas_gerenciadas, django_db_setup):
    yield


@pytest.fixture
def usuario(django_user_model):
    return django_user_model.objects.create_user(username="leitor", password="senha-de-teste-123")


@pytest.fixture
def cliente():
    return APIClient()


@pytest.fixture
def cliente_autenticado(usuario):
    cliente = APIClient()
    cliente.force_authenticate(usuario)
    return cliente
