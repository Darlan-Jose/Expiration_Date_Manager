from rest_framework import serializers

from .models import Categoria, Lote, Produto, ProdutoSKU


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ["id", "nome", "dias_atencao", "dias_critico"]

    def validate(self, attrs):
        dias_atencao = attrs.get(
            "dias_atencao", getattr(self.instance, "dias_atencao", None)
        )
        dias_critico = attrs.get(
            "dias_critico", getattr(self.instance, "dias_critico", None)
        )
        if dias_critico is not None and dias_atencao is not None and dias_critico >= dias_atencao:
            raise serializers.ValidationError(
                "'dias_critico' deve ser menor que 'dias_atencao'."
            )
        return attrs


class ProdutoSKUSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProdutoSKU
        fields = ["id", "produto", "codigo_barras"]


class ProdutoSerializer(serializers.ModelSerializer):
    categoria_nome = serializers.CharField(source="categoria.nome", read_only=True)
    skus = ProdutoSKUSerializer(many=True, read_only=True)

    class Meta:
        model = Produto
        fields = ["id", "nome", "categoria", "categoria_nome", "preco_venda", "skus"]


class LoteSerializer(serializers.ModelSerializer):
    produto_nome = serializers.CharField(source="produto.nome", read_only=True)
    dias_vencido = serializers.ReadOnlyField()

    class Meta:
        model = Lote
        fields = [
            "id",
            "produto",
            "produto_nome",
            "nome_lote",
            "quantidade",
            "custo_unitario_compra",
            "nivel_vencimento",
            "esgotado",
            "dias_vencido",
            "data_cadastro",
            "data_validade",
            "tempo_vencimento",
        ]
        read_only_fields = ["id", "nome_lote", "data_cadastro", "nivel_vencimento"]

    def validate(self, attrs):
        """Replica Lote.clean() aqui para o erro voltar como 400 da API."""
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
