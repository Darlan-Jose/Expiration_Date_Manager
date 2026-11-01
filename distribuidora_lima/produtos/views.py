from rest_framework import filters, viewsets

from .models import Categoria, Lote, Produto, ProdutoSKU
from .serializers import (
    CategoriaSerializer,
    LoteSerializer,
    ProdutoSerializer,
    ProdutoSKUSerializer,
)


class CategoriaViewSet(viewsets.ModelViewSet):
    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer


class ProdutoViewSet(viewsets.ModelViewSet):
    queryset = Produto.objects.select_related("categoria").prefetch_related("skus").all()
    serializer_class = ProdutoSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["nome", "skus__codigo_barras"]
    ordering_fields = ["nome", "preco_venda"]


class ProdutoSKUViewSet(viewsets.ModelViewSet):
    queryset = ProdutoSKU.objects.select_related("produto").all()
    serializer_class = ProdutoSKUSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["codigo_barras", "produto__nome"]


class LoteViewSet(viewsets.ModelViewSet):
    """
    GET/POST /api/lotes/               (aceita ?search= e ?ordering=)
    GET/PUT/PATCH/DELETE /api/lotes/{id}/
    """

    queryset = Lote.objects.select_related("produto", "produto__categoria").all()
    serializer_class = LoteSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["nome_lote", "produto__nome"]
    ordering_fields = ["data_validade", "nivel_vencimento", "data_cadastro"]
