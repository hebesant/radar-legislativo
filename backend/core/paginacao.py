from rest_framework.pagination import PageNumberPagination


class PaginacaoPadrao(PageNumberPagination):
    """Paginação por número de página: ?pagina=2&itens=50 (máximo 100)."""

    page_size = 20
    page_query_param = "pagina"
    page_size_query_param = "itens"
    max_page_size = 100
