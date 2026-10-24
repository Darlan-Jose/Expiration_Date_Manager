from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from produtos.models import Categoria, Produto


class CalcularNivelVencimentoCommandTests(TestCase):
    """
    Categoria de referência usada na maioria dos testes:
        dias_atencao = 15
        dias_critico = 5

    Regra implementada no command:
        dias_restantes < 0                -> VENCIDO
        dias_restantes <= dias_critico    -> CRITICO
        dias_restantes <= dias_atencao    -> ATENCAO
        caso contrário                    -> OK
    """

    def setUp(self):
        self.categoria = Categoria.objects.create(
            nome="Frios", dias_atencao=15, dias_critico=5
        )

    def _criar_produto(self, dias_restantes, categoria=None, nome="Produto"):
        validade = timezone.now() + timedelta(days=dias_restantes)
        return Produto.objects.create(
            nome=nome,
            valor=1.0,
            categoria=categoria or self.categoria,
            data_validade=validade,
        )

    def _rodar_comando(self):
        saida = StringIO()
        call_command("calcular_nivel_vencimento", stdout=saida)
        return saida.getvalue()

    # --- Casos centrais de cada nível ---

    def test_produto_muito_longe_do_vencimento_fica_ok(self):
        produto = self._criar_produto(dias_restantes=20)
        self._rodar_comando()
        produto.refresh_from_db()
        self.assertEqual(produto.nivel_vencimento, Produto.NivelVencimento.OK)

    def test_produto_vencido_fica_vencido(self):
        produto = self._criar_produto(dias_restantes=-3)
        self._rodar_comando()
        produto.refresh_from_db()
        self.assertEqual(produto.nivel_vencimento, Produto.NivelVencimento.VENCIDO)

    # --- Casos de borda (off-by-one), os mais importantes de validar ---

    def test_produto_no_limite_exato_de_atencao_fica_atencao(self):
        # dias_restantes == dias_atencao (15) -> ainda entra em Atenção (<=)
        produto = self._criar_produto(dias_restantes=15)
        self._rodar_comando()
        produto.refresh_from_db()
        self.assertEqual(produto.nivel_vencimento, Produto.NivelVencimento.ATENCAO)

    def test_produto_um_dia_antes_do_limite_de_atencao_fica_ok(self):
        # dias_restantes == dias_atencao + 1 (16) -> ainda OK
        produto = self._criar_produto(dias_restantes=16)
        self._rodar_comando()
        produto.refresh_from_db()
        self.assertEqual(produto.nivel_vencimento, Produto.NivelVencimento.OK)

    def test_produto_no_limite_exato_de_critico_fica_critico(self):
        # dias_restantes == dias_critico (5) -> Crítico (<=)
        produto = self._criar_produto(dias_restantes=5)
        self._rodar_comando()
        produto.refresh_from_db()
        self.assertEqual(produto.nivel_vencimento, Produto.NivelVencimento.CRITICO)

    def test_produto_logo_acima_do_limite_de_critico_fica_atencao(self):
        # dias_restantes == dias_critico + 1 (6) -> Atenção
        produto = self._criar_produto(dias_restantes=6)
        self._rodar_comando()
        produto.refresh_from_db()
        self.assertEqual(produto.nivel_vencimento, Produto.NivelVencimento.ATENCAO)

    def test_produto_que_vence_hoje_fica_critico(self):
        # dias_restantes == 0: ainda não é "vencido" (isso só vale para < 0),
        # mas cai em Crítico por estar dentro da janela de dias_critico.
        produto = self._criar_produto(dias_restantes=0)
        self._rodar_comando()
        produto.refresh_from_db()
        self.assertEqual(produto.nivel_vencimento, Produto.NivelVencimento.CRITICO)

    # --- Thresholds por categoria ---

    def test_mesma_quantidade_de_dias_classifica_diferente_por_categoria(self):
        categoria_limpeza = Categoria.objects.create(
            nome="Limpeza", dias_atencao=60, dias_critico=20
        )
        produto_frios = self._criar_produto(
            dias_restantes=10, categoria=self.categoria, nome="Frios 10 dias"
        )
        produto_limpeza = self._criar_produto(
            dias_restantes=10, categoria=categoria_limpeza, nome="Limpeza 10 dias"
        )

        self._rodar_comando()

        produto_frios.refresh_from_db()
        produto_limpeza.refresh_from_db()
        # Frios (dias_critico=5, dias_atencao=15): 10 dias -> Atenção
        self.assertEqual(produto_frios.nivel_vencimento, Produto.NivelVencimento.ATENCAO)
        # Limpeza (dias_critico=20, dias_atencao=60): 10 dias -> Crítico
        self.assertEqual(
            produto_limpeza.nivel_vencimento, Produto.NivelVencimento.CRITICO
        )

    # --- Robustez do command ---

    def test_ignora_produto_sem_data_validade_sem_quebrar(self):
        produto = self._criar_produto(dias_restantes=20)
        # Força data_validade nula direto no banco (bypassa a validação do
        # model), simulando um dado legado/inconsistente.
        Produto.objects.filter(pk=produto.pk).update(data_validade=None)

        self._rodar_comando()  # não deve levantar exceção

        produto.refresh_from_db()
        self.assertIsNone(produto.nivel_vencimento)

    def test_segunda_execucao_nao_reprocessa_produtos_ja_corretos(self):
        self._criar_produto(dias_restantes=20)

        primeira_saida = self._rodar_comando()
        segunda_saida = self._rodar_comando()

        self.assertIn("1 atualizados", primeira_saida)
        self.assertIn("0 atualizados", segunda_saida)
