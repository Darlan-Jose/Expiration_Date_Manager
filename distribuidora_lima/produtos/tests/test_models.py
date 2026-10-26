from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.utils import timezone

from produtos.models import Categoria, Produto, get_categoria_padrao


class CategoriaModelTests(TestCase):
    def test_str_retorna_nome(self):
        categoria = Categoria.objects.create(nome="Frios")
        self.assertEqual(str(categoria), "Frios")

    def test_valores_padrao_de_threshold(self):
        categoria = Categoria.objects.create(nome="Limpeza")
        self.assertEqual(categoria.dias_atencao, 30)
        self.assertEqual(categoria.dias_critico, 7)

    def test_dias_critico_maior_ou_igual_a_dias_atencao_levanta_erro(self):
        categoria = Categoria(nome="Inválida", dias_atencao=5, dias_critico=10)
        with self.assertRaises(ValidationError):
            categoria.clean()

    def test_get_categoria_padrao_e_idempotente(self):
        # Chamar duas vezes não deve criar duas categorias "Sem Categoria".
        id_1 = get_categoria_padrao()
        id_2 = get_categoria_padrao()
        self.assertEqual(id_1, id_2)
        self.assertEqual(
            Categoria.objects.filter(nome="Sem Categoria").count(), 1
        )


class ProdutoModelTests(TestCase):
    def setUp(self):
        self.categoria = Categoria.objects.create(
            nome="Frios", dias_atencao=15, dias_critico=5
        )

    def _criar_produto(self, **overrides):
        dados = {
            "nome": "Iogurte",
            "valor": 5.99,
            "categoria": self.categoria,
        }
        dados.update(overrides)
        return Produto.objects.create(**dados)

    def test_sem_data_validade_e_sem_tempo_vencimento_levanta_erro(self):
        with self.assertRaises(ValidationError):
            self._criar_produto()

    def test_criacao_com_data_validade_explicita(self):
        validade = timezone.now() + timedelta(days=10)
        produto = self._criar_produto(data_validade=validade)
        self.assertEqual(produto.data_validade, validade)

    def test_tempo_vencimento_calcula_data_validade_automaticamente(self):
        antes = timezone.now()
        produto = self._criar_produto(tempo_vencimento=7)
        depois = timezone.now()

        self.assertIsNotNone(produto.data_validade)
        # data_validade deve cair entre (antes + 7 dias) e (depois + 7 dias)
        self.assertGreaterEqual(produto.data_validade, antes + timedelta(days=7))
        self.assertLessEqual(
            produto.data_validade, depois + timedelta(days=7, seconds=5)
        )

    def test_data_validade_explicita_nao_e_sobrescrita_por_tempo_vencimento(self):
        validade = timezone.now() + timedelta(days=30)
        produto = self._criar_produto(data_validade=validade, tempo_vencimento=7)
        # Quando os dois são informados, data_validade explícita prevalece.
        self.assertEqual(produto.data_validade, validade)

    def test_categoria_usa_default_quando_nao_informada(self):
        produto = Produto.objects.create(
            nome="Produto Genérico", valor=1.0, tempo_vencimento=5
        )
        self.assertEqual(produto.categoria.nome, "Sem Categoria")

    def test_codigo_barra_deve_ser_unico(self):
        self._criar_produto(tempo_vencimento=5, codigo_barra="789123000111")
        with self.assertRaises(IntegrityError):
            self._criar_produto(tempo_vencimento=5, codigo_barra="789123000111")

    def test_hard_delete_nao_permite_excluir_categoria_com_produtos_vinculados(self):
        self._criar_produto(tempo_vencimento=5)
        with self.assertRaises(ProtectedError):
            self.categoria.hard_delete()

    def test_delete_e_soft_apenas_marca_deletado_em(self):
        produto = self._criar_produto(tempo_vencimento=5)
        produto.delete()

        self.assertTrue(Produto.all_objects.filter(pk=produto.pk).exists())
        self.assertFalse(Produto.objects.filter(pk=produto.pk).exists())

        produto.refresh_from_db()
        self.assertIsNotNone(produto.deletado_em)
        self.assertTrue(produto.esta_excluido)

    def test_restore_desfaz_soft_delete(self):
        produto = self._criar_produto(tempo_vencimento=5)
        produto.delete()
        produto.restore()

        self.assertTrue(Produto.objects.filter(pk=produto.pk).exists())
        produto.refresh_from_db()
        self.assertIsNone(produto.deletado_em)
        self.assertFalse(produto.esta_excluido)

    def test_str_com_lote(self):
        produto = self._criar_produto(tempo_vencimento=5, lote="L001")
        self.assertEqual(str(produto), "Iogurte (lote: L001)")

    def test_str_sem_lote(self):
        produto = self._criar_produto(tempo_vencimento=5)
        self.assertEqual(str(produto), "Iogurte (lote: -)")
