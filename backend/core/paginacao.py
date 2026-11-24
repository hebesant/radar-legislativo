from rest_framework.filters import OrderingFilter
from rest_framework.pagination import PageNumberPagination


class OrdenacaoComAlias(OrderingFilter):
    """OrderingFilter que traduz nomes públicos para colunas reais.

    A view pode declarar `ordenacao_alias = {"campo_publico": "coluna" | ["coluna", ...]}`.
    Ex.: `data_apresentacao` é ordenada por `data_apresentacao_original`, pois
    o instante UTC fica nulo quando a Câmara não informa o fuso.
    """

    def get_ordering(self, request, queryset, view):
        # Só traduz/desempata a ordenação pedida na URL; a padrão do model fica intacta.
        ordering = super().get_ordering(request, queryset, view)
        if not ordering or not request.query_params.get(self.ordering_param):
            return ordering
        alias = getattr(view, "ordenacao_alias", None) or {}
        traduzida = []
        for termo in ordering:
            desc = termo.startswith("-")
            campos = alias.get(termo.lstrip("-"), termo.lstrip("-"))
            # O alias pode apontar para várias colunas (ex.: data + sequência).
            for campo in [campos] if isinstance(campos, str) else campos:
                traduzida.append(f"-{campo}" if desc else campo)
        # Desempate estável para a paginação não repetir/pular itens.
        if not any(t.lstrip("-") in ("pk", "id") for t in traduzida):
            traduzida.append("pk")
        return traduzida


class PaginacaoPadrao(PageNumberPagination):
    """Paginação por número de página: ?pagina=2&itens=50 (máximo 100)."""

    page_size = 20
    page_query_param = "pagina"
    page_size_query_param = "itens"
    max_page_size = 100
