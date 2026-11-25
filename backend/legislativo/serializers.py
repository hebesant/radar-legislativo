from django.db.models import Count
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import (
    Legislatura,
    Parlamentar,
    ParlamentarHistorico,
    Partido,
    Proposicao,
    ProposicaoAutor,
    ProposicaoTema,
    ProposicaoTramitacao,
    Tema,
    Votacao,
    Voto,
)

# ---------------------------------------------------------------------------
# Cadastros
# ---------------------------------------------------------------------------


class PartidoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Partido
        fields = ["id", "sigla", "nome", "url_logo"]


class LegislaturaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Legislatura
        fields = ["id", "data_inicio", "data_fim"]


class TemaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tema
        fields = ["cod", "nome"]


# ---------------------------------------------------------------------------
# Parlamentares
# ---------------------------------------------------------------------------


class ParlamentarResumoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Parlamentar
        fields = ["id", "nome", "url_foto"]


class ParlamentarSerializer(serializers.ModelSerializer):
    class Meta:
        model = Parlamentar
        fields = ["id", "nome", "nome_civil", "email", "url_foto"]


class ParlamentarDetalheSerializer(ParlamentarSerializer):
    legislaturas = serializers.SerializerMethodField(
        help_text="IDs das legislaturas em que o parlamentar consta."
    )

    class Meta(ParlamentarSerializer.Meta):
        fields = [*ParlamentarSerializer.Meta.fields, "legislaturas"]

    @extend_schema_field(serializers.ListField(child=serializers.IntegerField()))
    def get_legislaturas(self, obj):
        return sorted(obj.legislaturas.values_list("legislatura_id", flat=True))


class ParlamentarHistoricoSerializer(serializers.ModelSerializer):
    legislatura = serializers.IntegerField(source="legislatura_id")
    partido = serializers.IntegerField(
        source="partido_id",
        allow_null=True,
        help_text="ID do partido quando a fonte permitiu validar o vínculo.",
    )

    class Meta:
        model = ParlamentarHistorico
        fields = [
            "id",
            "legislatura",
            "data_hora",
            "data_hora_original",
            "partido",
            "sigla_partido",
            "uri_partido",
            "sigla_uf",
            "nome",
            "nome_eleitoral",
            "url_foto",
            "email",
            "situacao",
            "condicao_eleitoral",
            "descricao_status",
        ]


# ---------------------------------------------------------------------------
# Proposições
# ---------------------------------------------------------------------------


class ProposicaoResumoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Proposicao
        fields = [
            "id",
            "sigla_tipo",
            "numero",
            "ano",
            "ementa",
            "data_apresentacao",
            "data_apresentacao_original",
            "cod_situacao",
            "descricao_situacao",
        ]


class ProposicaoTemaSerializer(serializers.ModelSerializer):
    cod = serializers.IntegerField(source="tema.cod")
    nome = serializers.CharField(source="tema.nome", allow_null=True)

    class Meta:
        model = ProposicaoTema
        fields = ["cod", "nome", "relevancia"]


class ProposicaoAutorSerializer(serializers.ModelSerializer):
    parlamentar = ParlamentarResumoSerializer(
        allow_null=True,
        help_text="Preenchido apenas quando o autor é um deputado identificado pela fonte.",
    )

    class Meta:
        model = ProposicaoAutor
        fields = [
            "ordem_assinatura",
            "nome",
            "tipo",
            "cod_tipo",
            "proponente",
            "uri_autor",
            "parlamentar",
        ]


class ProposicaoDetalheSerializer(serializers.ModelSerializer):
    temas = ProposicaoTemaSerializer(many=True)
    autores = ProposicaoAutorSerializer(many=True)

    class Meta:
        model = Proposicao
        fields = [
            "id",
            "sigla_tipo",
            "cod_tipo",
            "descricao_tipo",
            "numero",
            "ano",
            "ementa",
            "ementa_detalhada",
            "keywords",
            "data_apresentacao",
            "data_apresentacao_original",
            "url_inteiro_teor",
            "cod_situacao",
            "descricao_situacao",
            "uri_prop_principal",
            "uri_prop_anterior",
            "uri_prop_posterior",
            "temas",
            "autores",
        ]


class ProposicaoTramitacaoSerializer(serializers.ModelSerializer):
    ultimo_relator = ParlamentarResumoSerializer(
        allow_null=True,
        help_text="Último relator informado pela fonte; não identifica o relator deste evento.",
    )

    class Meta:
        model = ProposicaoTramitacao
        fields = [
            "sequencia",
            "data_hora",
            "data_hora_original",
            "sigla_orgao",
            "uri_orgao",
            "regime",
            "cod_tipo_tramitacao",
            "descricao_tramitacao",
            "cod_situacao",
            "descricao_situacao",
            "despacho",
            "ambito",
            "apreciacao",
            "url",
            "ultimo_relator",
        ]


# ---------------------------------------------------------------------------
# Votações e votos
# ---------------------------------------------------------------------------


class VotacaoResumoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Votacao
        fields = ["id", "data", "sigla_orgao", "descricao", "aprovacao"]


class VotacaoDaProposicaoSerializer(VotacaoResumoSerializer):
    objeto_possivel = serializers.BooleanField(
        help_text="A proposição consta entre os objetos possíveis (candidatos) da votação."
    )
    afetada = serializers.BooleanField(
        help_text="A proposição consta entre as proposições afetadas pela votação."
    )

    class Meta(VotacaoResumoSerializer.Meta):
        fields = [*VotacaoResumoSerializer.Meta.fields, "objeto_possivel", "afetada"]


class PlacarItemSerializer(serializers.Serializer):
    tipo_voto = serializers.CharField()
    total = serializers.IntegerField()


class VotacaoDetalheSerializer(serializers.ModelSerializer):
    objetos_possiveis = serializers.SerializerMethodField(
        help_text="Candidatos a objeto da votação; nenhum deles é tratado como confirmado."
    )
    proposicoes_afetadas = serializers.SerializerMethodField()
    placar = serializers.SerializerMethodField(
        help_text="Contagem dos votos correntes por tipo_voto, como recebidos da fonte."
    )

    class Meta:
        model = Votacao
        fields = [
            "id",
            "data",
            "data_hora_registro",
            "data_hora_registro_original",
            "sigla_orgao",
            "descricao",
            "aprovacao",
            "efeitos_registrados",
            "objetos_possiveis",
            "proposicoes_afetadas",
            "placar",
        ]

    @extend_schema_field(ProposicaoResumoSerializer(many=True))
    def get_objetos_possiveis(self, obj):
        proposicoes = Proposicao.objects.filter(votacoes_como_objeto__votacao=obj).order_by("id")
        return ProposicaoResumoSerializer(proposicoes, many=True).data

    @extend_schema_field(ProposicaoResumoSerializer(many=True))
    def get_proposicoes_afetadas(self, obj):
        proposicoes = Proposicao.objects.filter(votacoes_afetada__votacao=obj).order_by("id")
        return ProposicaoResumoSerializer(proposicoes, many=True).data

    @extend_schema_field(PlacarItemSerializer(many=True))
    def get_placar(self, obj):
        linhas = (
            Voto.correntes.filter(votacao=obj)
            .values("tipo_voto")
            .annotate(total=Count("id"))
            .order_by("-total", "tipo_voto")
        )
        return PlacarItemSerializer(linhas, many=True).data


class VotoSerializer(serializers.ModelSerializer):
    """Voto com o contexto recebido da fonte (nome, partido e UF no momento)."""

    parlamentar = ParlamentarResumoSerializer(allow_null=True)
    legislatura = serializers.IntegerField(source="legislatura_id", allow_null=True)

    class Meta:
        model = Voto
        fields = [
            "tipo_voto",
            "data_registro_voto",
            "data_registro_voto_original",
            "parlamentar",
            "nome_parlamentar",
            "uri_parlamentar",
            "sigla_partido",
            "uri_partido",
            "sigla_uf",
            "legislatura",
        ]


class VotoDoParlamentarSerializer(serializers.ModelSerializer):
    votacao = VotacaoResumoSerializer()

    class Meta:
        model = Voto
        fields = [
            "votacao",
            "tipo_voto",
            "data_registro_voto",
            "data_registro_voto_original",
            "sigla_partido",
            "sigla_uf",
        ]


# ---------------------------------------------------------------------------
# Agregações
# ---------------------------------------------------------------------------


class ProposicaoTipoSerializer(serializers.Serializer):
    sigla_tipo = serializers.CharField()
    descricao_tipo = serializers.CharField(allow_null=True)
    total = serializers.IntegerField()


class ParlamentaresPorLegislaturaSerializer(serializers.Serializer):
    legislatura = serializers.IntegerField()
    parlamentares = serializers.IntegerField()


class EstatisticasSerializer(serializers.Serializer):
    proposicoes = serializers.IntegerField()
    parlamentares = serializers.IntegerField()
    votacoes = serializers.IntegerField()
    votos = serializers.IntegerField(help_text="Somente votos correntes.")
    partidos = serializers.IntegerField()
    temas = serializers.IntegerField()
    legislaturas = serializers.IntegerField()
    por_legislatura = ParlamentaresPorLegislaturaSerializer(many=True)
