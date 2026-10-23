from django.core.management.base import BaseCommand
from django.utils import timezone

from produtos.models import Produto


class Command(BaseCommand):
    """
    Recalcula o nivel_vencimento de todos os produtos, usando os thresholds
    (dias_atencao / dias_critico) definidos na categoria de cada produto.
    """

    help = "Recalcula o nivel_vencimento de todos os produtos com base nos thresholds da categoria."

    def handle(self, *args, **options):
        hoje = timezone.now().date()

        produtos = list(
            Produto.objects.select_related("categoria").exclude(data_validade__isnull=True)
        )
        para_atualizar = []

        for produto in produtos:
            dias_restantes = (produto.data_validade.date() - hoje).days
            categoria = produto.categoria

            if dias_restantes < 0:
                novo_nivel = Produto.NivelVencimento.VENCIDO
            elif dias_restantes <= categoria.dias_critico:
                novo_nivel = Produto.NivelVencimento.CRITICO
            elif dias_restantes <= categoria.dias_atencao:
                novo_nivel = Produto.NivelVencimento.ATENCAO
            else:
                novo_nivel = Produto.NivelVencimento.OK

            if produto.nivel_vencimento != novo_nivel:
                produto.nivel_vencimento = novo_nivel
                para_atualizar.append(produto)

        if para_atualizar:
            Produto.objects.bulk_update(para_atualizar, ["nivel_vencimento"])

        self.stdout.write(
            self.style.SUCCESS(
                f"Concluído: {len(produtos)} produtos verificados, "
                f"{len(para_atualizar)} atualizados."
            )
        )
