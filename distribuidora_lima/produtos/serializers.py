from rest_framework import serializers

from .models import Categoria, Produto


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ["id", "nome"]


class ProdutoSerializer(serializers.ModelSerializer):
    categoria_nome = serializers.CharField(source="categoria.nome", read_only=True)

    class Meta:
        model = Produto
        fields = [
            "id",
            "nome",
            "lote",
            "categoria",
            "categoria_nome",
            "valor_aquisicao",
            "valor",
            "qtd_lote",
            "nivel_vencimento",
            "data_cadastro",
            "data_validade",
            "tempo_vencimento",
            "codigo_barra",
        ]
        read_only_fields = ["id", "data_cadastro", "nivel_vencimento"]

    def validate(self, attrs):
        data_validade = attrs.get(
            "data_validade", getattr(self.instance, "data_validade", None)
        )
        tempo_vencimento = attrs.get(
            "tempo_vencimento", getattr(self.instance, "tempo_vencimento", None)
        )
        if not data_validade and not tempo_vencimento:
            raise serializers.ValidationError(
                "Informe 'data_validade' ou 'tempo_vencimento' (pelo menos um dos dois)."
            )
        return attrs
