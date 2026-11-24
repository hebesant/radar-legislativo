"""Endpoints somente leitura dos dados legislativos."""

from django.db.models import Count, Exists, Max, OuterRef, Q
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.decorators import action, api_view
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response

from . import filtros, serializers
from .models import (
    Legislatura,
    Parlamentar,
    ParlamentarLegislatura,
    ParlamentarHistorico,
    Partido,
    Proposicao,
    ProposicaoTramitacao,
    Tema,
    Votacao,
    VotacaoObjeto,
    VotacaoProposicao,
    Voto,
)


class LeituraViewSet(viewsets.ReadOnlyModelViewSet):
    """Base com filtros e ordenação configuráveis por ação.

    `filtros_por_acao` e `ordenacao_por_acao` permitem que as sub-rotas
    (@action) tenham filtros próprios, refletidos também no OpenAPI.
    """

    queryset_base = None
    filtros_por_acao: dict = {}
    ordenacao_por_acao: dict = {}
    # Nome público do campo de ordenação -> coluna real (ver core.paginacao).
    ordenacao_alias: dict = {}

    @property
    def queryset(self):
        # Na geração do OpenAPI, as sub-rotas filtram outro model (ex.: votos
        # de um parlamentar) e o drf-spectacular deduz o model pelo queryset.
        if getattr(self, "swagger_fake_view", False):
            filtro = self.filterset_class
            if filtro is not None:
                return filtro._meta.model.objects.none()
        return self.queryset_base

    @property
    def filterset_class(self):
        return self.filtros_por_acao.get(getattr(self, "action", None))

    @property
    def ordering_fields(self):
        return self.ordenacao_por_acao.get(getattr(self, "action", None), [])

    def get_object(self):
        if self.action in ("list", "retrieve"):
            return super().get_object()
        # Sub-rotas: o objeto pai é buscado sem os filtros da sub-rota, que
        # se aplicam a outro model (ex.: filtros de voto em /votacoes/{id}/votos/).
        chave = self.lookup_url_kwarg or self.lookup_field
        objeto = get_object_or_404(self.get_queryset(), **{self.lookup_field: self.kwargs[chave]})
        self.check_object_permissions(self.request, objeto)
        return objeto

    def listar(self, queryset, serializer_class):
        queryset = self.filter_queryset(queryset)
        pagina = self.paginate_queryset(queryset)
        serializer = serializer_class(pagina, many=True, context=self.get_serializer_context())
        return self.get_paginated_response(serializer.data)


# ---------------------------------------------------------------------------
# Cadastros
# ---------------------------------------------------------------------------


@extend_schema_view(
    list=extend_schema(summary="Listar legislaturas", tags=["Cadastros"]),
    retrieve=extend_schema(summary="Detalhar legislatura", tags=["Cadastros"]),
)
class LegislaturaViewSet(LeituraViewSet):
    queryset_base = Legislatura.objects.all()
    serializer_class = serializers.LegislaturaSerializer
    ordenacao_por_acao = {"list": ["id", "data_inicio"]}


@extend_schema_view(
    list=extend_schema(summary="Listar partidos", tags=["Cadastros"]),
    retrieve=extend_schema(summary="Detalhar partido", tags=["Cadastros"]),
)
class PartidoViewSet(LeituraViewSet):
    queryset_base = Partido.objects.all()
    serializer_class = serializers.PartidoSerializer
    ordenacao_por_acao = {"list": ["sigla", "nome", "id"]}


@extend_schema_view(
    list=extend_schema(summary="Listar temas", tags=["Cadastros"]),
    retrieve=extend_schema(summary="Detalhar tema", tags=["Cadastros"]),
)
class TemaViewSet(LeituraViewSet):
    queryset_base = Tema.objects.all()
    serializer_class = serializers.TemaSerializer
    ordenacao_por_acao = {"list": ["cod", "nome"]}


# ---------------------------------------------------------------------------
# Parlamentares
# ---------------------------------------------------------------------------


@extend_schema_view(
    list=extend_schema(summary="Listar parlamentares", tags=["Parlamentares"]),
    retrieve=extend_schema(summary="Detalhar parlamentar", tags=["Parlamentares"]),
)
class ParlamentarViewSet(LeituraViewSet):
    queryset_base = Parlamentar.objects.all()
    filtros_por_acao = {
        "list": filtros.ParlamentarFiltro,
        "votos": filtros.VotoFiltro,
        "proposicoes": filtros.ProposicaoFiltro,
    }
    ordenacao_por_acao = {
        "list": ["nome", "id"],
        "proposicoes": ["id", "ano", "numero", "data_apresentacao"],
    }
    ordenacao_alias = {"data_apresentacao": "data_apresentacao_original"}

    def get_serializer_class(self):
        if self.action == "retrieve":
            return serializers.ParlamentarDetalheSerializer
        return serializers.ParlamentarSerializer

    @extend_schema(
        summary="Histórico do parlamentar",
        description=(
            "Eventos correntes (`ativo = true`) recebidos de /deputados/{id}/historico, "
            "com partido, UF e nomes do momento. Não são períodos prontos de mandato."
        ),
        tags=["Parlamentares"],
        responses=serializers.ParlamentarHistoricoSerializer(many=True),
    )
    @action(detail=True, methods=["get"])
    def historico(self, request, pk=None):
        parlamentar = self.get_object()
        queryset = ParlamentarHistorico.correntes.filter(parlamentar=parlamentar).order_by(
            "legislatura_id", "data_hora", "data_hora_original", "id"
        )
        return self.listar(queryset, serializers.ParlamentarHistoricoSerializer)

    @extend_schema(
        summary="Votos do parlamentar",
        description="Votos correntes do parlamentar, das votações mais recentes às mais antigas.",
        tags=["Parlamentares"],
        responses=serializers.VotoDoParlamentarSerializer(many=True),
    )
    @action(detail=True, methods=["get"])
    def votos(self, request, pk=None):
        parlamentar = self.get_object()
        queryset = (
            Voto.correntes.filter(parlamentar=parlamentar)
            .select_related("votacao")
            .order_by("-votacao__data", "votacao_id")
        )
        return self.listar(queryset, serializers.VotoDoParlamentarSerializer)

    @extend_schema(
        summary="Proposições de autoria do parlamentar",
        tags=["Parlamentares"],
        responses=serializers.ProposicaoResumoSerializer(many=True),
    )
    @action(detail=True, methods=["get"])
    def proposicoes(self, request, pk=None):
        parlamentar = self.get_object()
        queryset = Proposicao.objects.filter(autores__parlamentar=parlamentar).distinct()
        return self.listar(queryset, serializers.ProposicaoResumoSerializer)


# ---------------------------------------------------------------------------
# Proposições
# ---------------------------------------------------------------------------


@extend_schema_view(
    list=extend_schema(summary="Listar proposições", tags=["Proposições"]),
    retrieve=extend_schema(
        summary="Detalhar proposição",
        description="Inclui temas e autores. Tramitações, relacionadas e votações têm rotas próprias.",
        tags=["Proposições"],
    ),
)
class ProposicaoViewSet(LeituraViewSet):
    queryset_base = Proposicao.objects.all()
    filtros_por_acao = {"list": filtros.ProposicaoFiltro}
    ordenacao_por_acao = {
        "list": ["id", "ano", "numero", "sigla_tipo", "data_apresentacao"],
        "tramitacoes": ["sequencia", "data_hora"],
    }
    # A Câmara envia datas sem fuso; o instante UTC fica nulo e o texto original
    # (ISO "AAAA-MM-DDTHH:MM") é o que permite ordenar cronologicamente.
    ordenacao_alias = {
        "data_apresentacao": "data_apresentacao_original",
        # Mesmo horário: desempata pela sequência da Câmara.
        "data_hora": ["data_hora_original", "sequencia"],
    }

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == "retrieve":
            queryset = queryset.prefetch_related("temas__tema", "autores__parlamentar")
        return queryset

    def get_serializer_class(self):
        if self.action == "retrieve":
            return serializers.ProposicaoDetalheSerializer
        return serializers.ProposicaoResumoSerializer

    @extend_schema(
        summary="Tipos de proposição presentes na base",
        description=(
            "Siglas existentes nas proposições coletadas, com a descrição recebida "
            "e o total. Útil para montar o filtro `sigla_tipo`. Lista sem paginação."
        ),
        tags=["Proposições"],
        responses=serializers.ProposicaoTipoSerializer(many=True),
    )
    @action(detail=False, methods=["get"], pagination_class=None, filter_backends=[])
    def tipos(self, request):
        linhas = (
            Proposicao.objects.order_by()
            .values("sigla_tipo")
            .annotate(descricao_tipo=Max("descricao_tipo"), total=Count("id"))
            .order_by("-total", "sigla_tipo")
        )
        return Response(serializers.ProposicaoTipoSerializer(linhas, many=True).data)

    @extend_schema(
        summary="Tramitações da proposição",
        description=(
            "Ordenadas por `sequencia` (padrão). A sequência pode ter lacunas e "
            "não determina a ordem cronológica."
        ),
        tags=["Proposições"],
        responses=serializers.ProposicaoTramitacaoSerializer(many=True),
    )
    @action(detail=True, methods=["get"])
    def tramitacoes(self, request, pk=None):
        proposicao = self.get_object()
        queryset = (
            ProposicaoTramitacao.objects.filter(proposicao=proposicao)
            .select_related("ultimo_relator")
            .order_by("sequencia")
        )
        return self.listar(queryset, serializers.ProposicaoTramitacaoSerializer)

    @extend_schema(
        summary="Proposições relacionadas",
        description=(
            "Proposições retornadas por /proposicoes/{id}/relacionadas na Câmara, "
            "na direção observada. A fonte não informa o tipo da relação."
        ),
        tags=["Proposições"],
        responses=serializers.ProposicaoResumoSerializer(many=True),
    )
    @action(detail=True, methods=["get"])
    def relacionadas(self, request, pk=None):
        proposicao = self.get_object()
        queryset = Proposicao.objects.filter(relacionada_por__proposicao=proposicao).order_by("id")
        return self.listar(queryset, serializers.ProposicaoResumoSerializer)

    @extend_schema(
        summary="Votações ligadas à proposição",
        description=(
            "Votações em que a proposição é objeto possível (candidato) e/ou "
            "proposição afetada. Os dois papéis são informados separadamente."
        ),
        tags=["Proposições"],
        responses=serializers.VotacaoDaProposicaoSerializer(many=True),
    )
    @action(detail=True, methods=["get"])
    def votacoes(self, request, pk=None):
        proposicao = self.get_object()
        como_objeto = VotacaoObjeto.objects.filter(
            votacao_id=OuterRef("pk"), proposicao=proposicao
        )
        como_afetada = VotacaoProposicao.objects.filter(
            votacao_id=OuterRef("pk"), proposicao=proposicao
        )
        queryset = (
            Votacao.objects.annotate(
                objeto_possivel=Exists(como_objeto), afetada=Exists(como_afetada)
            )
            .filter(Q(objeto_possivel=True) | Q(afetada=True))
            .order_by("-data", "id")
        )
        return self.listar(queryset, serializers.VotacaoDaProposicaoSerializer)


# ---------------------------------------------------------------------------
# Votações
# ---------------------------------------------------------------------------


@extend_schema_view(
    list=extend_schema(summary="Listar votações", tags=["Votações"]),
    retrieve=extend_schema(
        summary="Detalhar votação",
        description=(
            "Inclui objetos possíveis, proposições afetadas e placar dos votos "
            "correntes. `aprovacao` nula não significa rejeição."
        ),
        tags=["Votações"],
    ),
)
class VotacaoViewSet(LeituraViewSet):
    queryset_base = Votacao.objects.all()
    filtros_por_acao = {"list": filtros.VotacaoFiltro, "votos": filtros.VotoFiltro}
    ordenacao_por_acao = {
        "list": ["data", "id", "sigla_orgao"],
        "votos": ["nome_parlamentar", "sigla_partido", "sigla_uf", "tipo_voto"],
    }
    lookup_value_regex = r"[^/]+"

    def get_serializer_class(self):
        if self.action == "retrieve":
            return serializers.VotacaoDetalheSerializer
        return serializers.VotacaoResumoSerializer

    @extend_schema(
        summary="Votos da votação",
        description=(
            "Votos correntes (`ativo = true`) com nome, partido e UF recebidos "
            "junto com o voto. Deputados não listados não recebem voto fictício."
        ),
        tags=["Votações"],
        responses=serializers.VotoSerializer(many=True),
    )
    @action(detail=True, methods=["get"])
    def votos(self, request, pk=None):
        votacao = self.get_object()
        queryset = (
            Voto.correntes.filter(votacao=votacao)
            .select_related("parlamentar")
            .order_by("nome_parlamentar", "id")
        )
        return self.listar(queryset, serializers.VotoSerializer)


# ---------------------------------------------------------------------------
# Estatísticas
# ---------------------------------------------------------------------------


@extend_schema(
    summary="Totais da base",
    description=(
        "Contagens gerais para o painel inicial. Votos consideram apenas os "
        "correntes (`ativo = true`). `por_legislatura` conta parlamentares por "
        "legislatura em que constam."
    ),
    tags=["Estatísticas"],
    responses=serializers.EstatisticasSerializer,
)
@api_view(["GET"])
def estatisticas(request):
    por_legislatura = (
        ParlamentarLegislatura.objects.order_by()
        .values("legislatura_id")
        .annotate(parlamentares=Count("parlamentar_id", distinct=True))
        .order_by("-legislatura_id")
    )
    dados = {
        "proposicoes": Proposicao.objects.count(),
        "parlamentares": Parlamentar.objects.count(),
        "votacoes": Votacao.objects.count(),
        "votos": Voto.correntes.count(),
        "partidos": Partido.objects.count(),
        "temas": Tema.objects.count(),
        "legislaturas": Legislatura.objects.count(),
        "por_legislatura": [
            {"legislatura": linha["legislatura_id"], "parlamentares": linha["parlamentares"]}
            for linha in por_legislatura
        ],
    }
    return Response(serializers.EstatisticasSerializer(dados).data)
