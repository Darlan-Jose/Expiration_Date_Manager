from rest_framework import filters, viewsets

from .models import Categoria, Produto
from .serializers import CategoriaSerializer, ProdutoSerializer


class CategoriaViewSet(viewsets.ModelViewSet):

    queryset = Categoria.objects.all()
    serializer_class = CategoriaSerializer


class ProdutoViewSet(viewsets.ModelViewSet):

    queryset = Produto.objects.select_related("categoria").all()
    serializer_class = ProdutoSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["nome", "codigo_barra", "lote"]
    ordering_fields = ["data_validade", "nivel_vencimento", "valor", "data_cadastro"]
