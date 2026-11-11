from django.db.models import Exists, OuterRef, Q
from django_filters import rest_framework as filters
from rest_framework.exceptions import ValidationError

from .models import ParlamentarHistorico, Parlamentar, Proposicao, Votacao, Voto


def _lista_maiuscula(valor: str) -> list[str]:
    return [item.strip().upper() for item in valor.split(",") if item.strip()]


class ParlamentarFiltro(filters.FilterSet):
    nome = filters.CharFilter(
        method="filtrar_nome",
        help_text="Trecho do nome parlamentar ou do nome civil (sem diferenciar maiúsculas).",
    )
    legislatura = filters.NumberFilter(
        field_name="legislaturas__legislatura_id",
        help_text="ID da legislatura em que o parlamentar consta.",
    )
    sigla_partido = filters.CharFilter(
        method="filtrar_pelo_historico",
        help_text=(
            "Parlamentares com algum evento corrente de histórico com essa sigla "
            "de partido (restrito à legislatura, se informada). Não representa o "
            "partido atual nem um período de filiação."
        ),
    )
    sigla_uf = filters.CharFilter(
        method="filtrar_pelo_historico",
        help_text=(
            "Parlamentares com algum evento corrente de histórico com essa UF "
            "(restrito à legislatura, se informada)."
        ),
    )

    class Meta:
        model = Parlamentar
        fields = ["nome", "legislatura", "sigla_partido", "sigla_uf"]

    def filtrar_nome(self, queryset, name, value):
        return queryset.filter(Q(nome__icontains=value) | Q(nome_civil__icontains=value))

    def filtrar_pelo_historico(self, queryset, name, value):
        eventos = ParlamentarHistorico.correntes.filter(
            parlamentar_id=OuterRef("pk"), **{f"{name}__iexact": value}
        )
        legislatura = self.form.cleaned_data.get("legislatura")
        if legislatura is not None:
            eventos = eventos.filter(legislatura_id=legislatura)
        return queryset.filter(Exists(eventos))


class ProposicaoFiltro(filters.FilterSet):
    sigla_tipo = filters.CharFilter(
        method="filtrar_sigla_tipo",
        help_text="Uma ou mais siglas separadas por vírgula, ex.: PL,PEC.",
    )
    ano = filters.NumberFilter(help_text="Ano informado pela Câmara (0 é preservado como recebido).")
    numero = filters.NumberFilter()
    cod_situacao = filters.NumberFilter()
    tema = filters.NumberFilter(field_name="temas__tema_id", help_text="Código do tema.")
    autor = filters.NumberFilter(
        field_name="autores__parlamentar_id", help_text="ID do parlamentar autor."
    )
    q = filters.CharFilter(
        method="filtrar_texto",
        help_text="Busca textual em ementa, ementa detalhada e keywords.",
    )

    class Meta:
        model = Proposicao
        fields = ["sigla_tipo", "ano", "numero", "cod_situacao", "tema", "autor", "q"]

    def filtrar_sigla_tipo(self, queryset, name, value):
        siglas = _lista_maiuscula(value)
        return queryset.filter(sigla_tipo__in=siglas) if siglas else queryset

    def filtrar_texto(self, queryset, name, value):
        return queryset.filter(
            Q(ementa__icontains=value)
            | Q(ementa_detalhada__icontains=value)
            | Q(keywords__icontains=value)
        )

    @property
    def qs(self):
        # Filtros por associações (tema, autor) podem repetir linhas.
        return super().qs.distinct()


class VotacaoFiltro(filters.FilterSet):
    data_inicio = filters.DateFilter(field_name="data", lookup_expr="gte")
    data_fim = filters.DateFilter(field_name="data", lookup_expr="lte")
    sigla_orgao = filters.CharFilter(lookup_expr="iexact")
    aprovacao = filters.BooleanFilter(
        help_text="true/false. Votações com aprovação nula não entram em nenhum dos dois."
    )
    proposicao = filters.NumberFilter(
        method="filtrar_proposicao",
        help_text="Votações em que a proposição é objeto possível ou proposição afetada.",
    )

    class Meta:
        model = Votacao
        fields = ["data_inicio", "data_fim", "sigla_orgao", "aprovacao", "proposicao"]

    def filtrar_proposicao(self, queryset, name, value):
        return queryset.filter(
            Q(objetos_possiveis__proposicao_id=value)
            | Q(proposicoes_afetadas__proposicao_id=value)
        ).distinct()

    def is_valid(self):
        valido = super().is_valid()
        if valido:
            inicio = self.form.cleaned_data.get("data_inicio")
            fim = self.form.cleaned_data.get("data_fim")
            if inicio and fim and inicio > fim:
                raise ValidationError({"data_fim": ["Deve ser igual ou posterior a data_inicio."]})
        return valido


class VotoFiltro(filters.FilterSet):
    tipo_voto = filters.CharFilter(lookup_expr="iexact", help_text="Ex.: Sim, Não, Abstenção.")
    sigla_partido = filters.CharFilter(
        lookup_expr="iexact", help_text="Sigla recebida junto com o voto."
    )
    sigla_uf = filters.CharFilter(lookup_expr="iexact", help_text="UF recebida junto com o voto.")

    class Meta:
        model = Voto
        fields = ["tipo_voto", "sigla_partido", "sigla_uf"]
