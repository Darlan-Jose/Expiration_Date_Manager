from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import models


class Categoria(models.Model):
    """
    Tabela normalizada de categorias (Limpeza, Frios, Produtos de beleza, etc.).
    Evita categorias digitadas de forma inconsistente ("frios", "Frios",
    "FRIOS" virando 3 categorias diferentes).
    """

    nome = models.CharField(max_length=100, unique=True)
    dias_atencao = models.PositiveIntegerField(
        default=30,
        help_text="A partir de quantos dias antes do vencimento o produto entra em nível 'Atenção'.",
    )
    dias_critico = models.PositiveIntegerField(
        default=7,
        help_text="A partir de quantos dias antes do vencimento o produto entra em nível 'Crítico'.",
    )

    class Meta:
        db_table = "categorias"
        verbose_name = "Categoria"
        verbose_name_plural = "Categorias"
        ordering = ["nome"]

    def clean(self):
        if self.dias_critico >= self.dias_atencao:
            raise ValidationError(
                "'dias_critico' deve ser menor que 'dias_atencao'."
            )

    def __str__(self):
        return self.nome


def get_categoria_padrao():
    categoria, _ = Categoria.objects.get_or_create(nome="Sem Categoria")
    return categoria.pk


class Produto(models.Model):

    class NivelVencimento(models.IntegerChoices):
        OK = 0, "OK"
        ATENCAO = 1, "Atenção"
        CRITICO = 2, "Crítico"
        VENCIDO = 3, "Vencido"

    nome = models.CharField(max_length=255)
    lote = models.CharField(max_length=100, null=True, blank=True)
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        default=get_categoria_padrao,
        related_name="produtos",
    )
    valor_aquisicao = models.FloatField(null=True, blank=True)
    valor = models.FloatField()
    qtd_lote = models.PositiveIntegerField(null=True, blank=True)
    nivel_vencimento = models.IntegerField(
        choices=NivelVencimento.choices,
        null=True,
        blank=True,
    )
    data_cadastro = models.DateTimeField(auto_now_add=True)
    data_validade = models.DateTimeField(null=True, blank=True)
    tempo_vencimento = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Dias até o vencimento, para produtos sem data fixa.",
    )
    codigo_barra = models.CharField(
        max_length=50, null=True, blank=True, unique=True
    )

    class Meta:
        db_table = "produtos"
        verbose_name = "Produto"
        verbose_name_plural = "Produtos"
        ordering = ["data_validade"]

    def clean(self):
        if not self.data_validade and not self.tempo_vencimento:
            raise ValidationError(
                "Informe 'data_validade' ou 'tempo_vencimento' (pelo menos um dos dois)."
            )

    def save(self, *args, **kwargs):
        # Se só tempo_vencimento foi informado, calcula data_validade
        # a partir da data de cadastro (ou de hoje, na criação).
        if not self.data_validade and self.tempo_vencimento:
            from django.utils import timezone

            base = self.data_cadastro or timezone.now()
            self.data_validade = base + timedelta(days=self.tempo_vencimento)

        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nome} (lote: {self.lote or '-'})"
