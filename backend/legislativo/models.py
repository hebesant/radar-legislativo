"""Models não gerenciados das tabelas legislativas.

Fonte da verdade: data-api/radar_data/schema.py e a migration Alembic 0001.
Qualquer mudança no esquema deve ser feita lá e refletida aqui.

Regras do contrato (docs/dados-coleta/decisoes-modelo-e-coleta.md):
- `parlamentar_historico` e `voto` possuem `ativo`; consultas correntes
  filtram `ativo = true` (ver managers `correntes`).
- Campos `*_original` guardam o texto recebido; o instante UTC pode ser nulo.
- `on_delete=DO_NOTHING`: o Django não exclui nada; o banco usa RESTRICT.
"""

from django.db import models


class ModeloLegislativo(models.Model):
    class Meta:
        abstract = True
        managed = False


class RegistrosCorrentes(models.Manager):
    """Somente registros que integram o conjunto atual validado da fonte."""

    def get_queryset(self):
        return super().get_queryset().filter(ativo=True)


class Partido(ModeloLegislativo):
    id = models.IntegerField(primary_key=True)
    url_logo = models.TextField(null=True)
    sigla = models.CharField(max_length=255)
    nome = models.CharField(max_length=255)

    class Meta(ModeloLegislativo.Meta):
        db_table = "partido"
        ordering = ["sigla"]

    def __str__(self) -> str:
        return self.sigla


class Legislatura(ModeloLegislativo):
    id = models.IntegerField(primary_key=True)
    data_inicio = models.DateField()
    data_fim = models.DateField()

    class Meta(ModeloLegislativo.Meta):
        db_table = "legislatura"
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"Legislatura {self.id}"


class Parlamentar(ModeloLegislativo):
    id = models.IntegerField(primary_key=True)
    url_foto = models.TextField(null=True)
    nome = models.CharField(max_length=255, null=True)
    nome_civil = models.CharField(max_length=255, null=True)
    email = models.CharField(max_length=255, null=True)

    class Meta(ModeloLegislativo.Meta):
        db_table = "parlamentar"
        ordering = ["nome", "id"]

    def __str__(self) -> str:
        return self.nome or f"Parlamentar {self.id}"


class ParlamentarLegislatura(ModeloLegislativo):
    id = models.AutoField(primary_key=True)
    parlamentar = models.ForeignKey(
        Parlamentar, models.DO_NOTHING, db_column="parlamentar_id", related_name="legislaturas"
    )
    legislatura = models.ForeignKey(
        Legislatura, models.DO_NOTHING, db_column="legislatura_id", related_name="parlamentares"
    )

    class Meta(ModeloLegislativo.Meta):
        db_table = "parlamentar_legislatura"


class ParlamentarHistorico(ModeloLegislativo):
    id = models.AutoField(primary_key=True)
    parlamentar = models.ForeignKey(
        Parlamentar, models.DO_NOTHING, db_column="parlamentar_id", related_name="historico"
    )
    legislatura = models.ForeignKey(
        Legislatura, models.DO_NOTHING, db_column="legislatura_id", related_name="+"
    )
    data_hora = models.DateTimeField(null=True)
    data_hora_original = models.TextField(null=True)
    partido = models.ForeignKey(
        Partido, models.DO_NOTHING, db_column="partido_id", null=True, related_name="+"
    )
    uri_partido = models.TextField(null=True)
    sigla_partido = models.CharField(max_length=255, null=True)
    sigla_uf = models.CharField(max_length=2, null=True)
    nome = models.CharField(max_length=255, null=True)
    nome_eleitoral = models.CharField(max_length=255, null=True)
    url_foto = models.TextField(null=True)
    email = models.CharField(max_length=255, null=True)
    situacao = models.TextField(null=True)
    condicao_eleitoral = models.TextField(null=True)
    descricao_status = models.TextField(null=True)
    chave_coleta = models.TextField()
    ativo = models.BooleanField(default=True)

    objects = models.Manager()
    correntes = RegistrosCorrentes()

    class Meta(ModeloLegislativo.Meta):
        db_table = "parlamentar_historico"


class Tema(ModeloLegislativo):
    cod = models.IntegerField(primary_key=True)
    nome = models.TextField(null=True)

    class Meta(ModeloLegislativo.Meta):
        db_table = "tema"
        ordering = ["cod"]

    def __str__(self) -> str:
        return self.nome or str(self.cod)


class Proposicao(ModeloLegislativo):
    id = models.IntegerField(primary_key=True)
    sigla_tipo = models.TextField()
    cod_tipo = models.IntegerField(null=True)
    descricao_tipo = models.TextField(null=True)
    numero = models.IntegerField()
    ano = models.IntegerField()
    ementa = models.TextField()
    ementa_detalhada = models.TextField(null=True)
    keywords = models.TextField(null=True)
    data_apresentacao = models.DateTimeField(null=True)
    data_apresentacao_original = models.TextField()
    url_inteiro_teor = models.TextField(null=True)
    cod_situacao = models.IntegerField(null=True)
    descricao_situacao = models.TextField(null=True)
    uri_prop_principal = models.TextField(null=True)
    uri_prop_anterior = models.TextField(null=True)
    uri_prop_posterior = models.TextField(null=True)

    class Meta(ModeloLegislativo.Meta):
        db_table = "proposicao"
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.sigla_tipo} {self.numero}/{self.ano}"


class ProposicaoRelacionada(ModeloLegislativo):
    id = models.AutoField(primary_key=True)
    proposicao = models.ForeignKey(
        Proposicao, models.DO_NOTHING, db_column="proposicao_id", related_name="relacionadas"
    )
    proposicao_relacionada = models.ForeignKey(
        Proposicao,
        models.DO_NOTHING,
        db_column="proposicao_relacionada_id",
        related_name="relacionada_por",
    )

    class Meta(ModeloLegislativo.Meta):
        db_table = "proposicao_relacionada"


class ProposicaoTema(ModeloLegislativo):
    id = models.AutoField(primary_key=True)
    proposicao = models.ForeignKey(
        Proposicao, models.DO_NOTHING, db_column="proposicao_id", related_name="temas"
    )
    tema = models.ForeignKey(Tema, models.DO_NOTHING, db_column="cod_tema", related_name="+")
    relevancia = models.IntegerField()

    class Meta(ModeloLegislativo.Meta):
        db_table = "proposicao_tema"


class ProposicaoAutor(ModeloLegislativo):
    id = models.AutoField(primary_key=True)
    proposicao = models.ForeignKey(
        Proposicao, models.DO_NOTHING, db_column="proposicao_id", related_name="autores"
    )
    parlamentar = models.ForeignKey(
        Parlamentar,
        models.DO_NOTHING,
        db_column="parlamentar_id",
        null=True,
        related_name="autorias",
    )
    nome = models.TextField()
    tipo = models.TextField()
    ordem_assinatura = models.IntegerField()
    proponente = models.BooleanField()
    uri_autor = models.TextField(null=True)
    cod_tipo = models.IntegerField(null=True)

    class Meta(ModeloLegislativo.Meta):
        db_table = "proposicao_autor"


class ProposicaoTramitacao(ModeloLegislativo):
    id = models.AutoField(primary_key=True)
    proposicao = models.ForeignKey(
        Proposicao, models.DO_NOTHING, db_column="proposicao_id", related_name="tramitacoes"
    )
    sequencia = models.IntegerField()
    data_hora = models.DateTimeField(null=True)
    data_hora_original = models.TextField()
    sigla_orgao = models.CharField(max_length=255)
    uri_orgao = models.TextField(null=True)
    regime = models.TextField(null=True)
    cod_tipo_tramitacao = models.CharField(max_length=255)
    descricao_tramitacao = models.TextField()
    cod_situacao = models.IntegerField(null=True)
    descricao_situacao = models.TextField(null=True)
    despacho = models.TextField(null=True)
    ambito = models.CharField(max_length=255, null=True)
    apreciacao = models.TextField(null=True)
    ultimo_relator = models.ForeignKey(
        Parlamentar,
        models.DO_NOTHING,
        db_column="ultimo_relator_id",
        null=True,
        related_name="+",
    )
    url = models.TextField(null=True)

    class Meta(ModeloLegislativo.Meta):
        db_table = "proposicao_tramitacao"


class Votacao(ModeloLegislativo):
    id = models.CharField(max_length=255, primary_key=True)
    data = models.DateField()
    data_hora_registro = models.DateTimeField(null=True)
    data_hora_registro_original = models.TextField(null=True)
    sigla_orgao = models.CharField(max_length=255)
    descricao = models.TextField(null=True)
    aprovacao = models.BooleanField(null=True)
    efeitos_registrados = models.JSONField(null=True)

    class Meta(ModeloLegislativo.Meta):
        db_table = "votacao"
        ordering = ["-data", "id"]

    def __str__(self) -> str:
        return self.id


class VotacaoObjeto(ModeloLegislativo):
    """Candidato a objeto da votação (objetosPossiveis); não é confirmação."""

    id = models.AutoField(primary_key=True)
    votacao = models.ForeignKey(
        Votacao, models.DO_NOTHING, db_column="votacao_id", related_name="objetos_possiveis"
    )
    proposicao = models.ForeignKey(
        Proposicao, models.DO_NOTHING, db_column="proposicao_id", related_name="votacoes_como_objeto"
    )

    class Meta(ModeloLegislativo.Meta):
        db_table = "votacao_objeto"


class VotacaoProposicao(ModeloLegislativo):
    """Proposição afetada pela votação (proposicoesAfetadas)."""

    id = models.AutoField(primary_key=True)
    votacao = models.ForeignKey(
        Votacao, models.DO_NOTHING, db_column="votacao_id", related_name="proposicoes_afetadas"
    )
    proposicao = models.ForeignKey(
        Proposicao, models.DO_NOTHING, db_column="proposicao_id", related_name="votacoes_afetada"
    )

    class Meta(ModeloLegislativo.Meta):
        db_table = "votacao_proposicao"


class Voto(ModeloLegislativo):
    id = models.AutoField(primary_key=True)
    votacao = models.ForeignKey(
        Votacao, models.DO_NOTHING, db_column="votacao_id", related_name="votos"
    )
    parlamentar = models.ForeignKey(
        Parlamentar, models.DO_NOTHING, db_column="parlamentar_id", null=True, related_name="votos"
    )
    tipo_voto = models.CharField(max_length=255)
    data_registro_voto = models.DateTimeField(null=True)
    data_registro_voto_original = models.TextField()
    nome_parlamentar = models.CharField(max_length=255, null=True)
    uri_parlamentar = models.TextField(null=True)
    sigla_partido = models.CharField(max_length=255, null=True)
    uri_partido = models.TextField(null=True)
    sigla_uf = models.CharField(max_length=2, null=True)
    legislatura = models.ForeignKey(
        Legislatura, models.DO_NOTHING, db_column="legislatura_id", null=True, related_name="+"
    )
    chave_coleta = models.TextField()
    ativo = models.BooleanField(default=True)

    objects = models.Manager()
    correntes = RegistrosCorrentes()

    class Meta(ModeloLegislativo.Meta):
        db_table = "voto"
