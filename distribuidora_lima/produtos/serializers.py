from rest_framework import serializers

from .models import Categoria, Produto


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
