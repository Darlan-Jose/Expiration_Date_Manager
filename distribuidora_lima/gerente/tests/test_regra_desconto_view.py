from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from produtos.models import Categoria, Lote, Produto, RegraDesconto
from usuarios.models import Usuario


class RegraDescontoAcessoTests(TestCase):
    """Controle de acesso da edição (GerenteRequiredMixin)."""

    def setUp(self):
        self.categoria = Categoria.objects.create(
            nome="Frios", dias_atencao=15, dias_critico=5
        )
        self.regra = RegraDesconto.objects.create(
            categoria=self.categoria, percentual=25, dias_para_vencimento=10
        )
        self.url = reverse("gerente:regra_desconto_update", args=[self.regra.pk])

    def test_usuario_nao_autenticado_e_redirecionado_para_login(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('gerente:login')}?next={self.url}")

    def test_usuario_caixa_recebe_403(self):
        usuario = Usuario.objects.create_user(
            username="caixa1",
            password="senha-teste-123",
            cpf="11111111111",
            tipo_funcionario=Usuario.TipoFuncionario.CAIXA,
        )
        self.client.force_login(usuario)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_usuario_gerente_acessa_normalmente(self):
        usuario = Usuario.objects.create_user(
            username="gerente1",
            password="senha-teste-123",
            cpf="22222222222",
            tipo_funcionario=Usuario.TipoFuncionario.GERENTE,
        )
        self.client.force_login(usuario)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)


class RegraDescontoEdicaoTests(TestCase):
    """Edição pela tela /descontos/regras/<pk>/editar/ (reaproveita o form da nova regra)."""

    def setUp(self):
        self.categoria = Categoria.objects.create(
            nome="Frios", dias_atencao=15, dias_critico=5
        )
        self.outra_categoria = Categoria.objects.create(
            nome="Limpeza", dias_atencao=10, dias_critico=3
        )
        self.regra = RegraDesconto.objects.create(
            categoria=self.categoria, percentual=25, dias_para_vencimento=10
        )
        self.url = reverse("gerente:regra_desconto_update", args=[self.regra.pk])
        self.create_url = reverse("gerente:regra_desconto_create")
        self.list_url = reverse("gerente:regra_desconto_list")

        self.usuario = Usuario.objects.create_user(
            username="gerente1",
            password="senha-teste-123",
            cpf="22222222222",
            tipo_funcionario=Usuario.TipoFuncionario.GERENTE,
        )
        self.client.force_login(self.usuario)

    def _dados(self, regra):
        return {
            "categoria": regra.categoria.pk,
            "percentual": regra.percentual,
            "dias_para_vencimento": regra.dias_para_vencimento,
        }

    def test_get_edicao_usa_template_da_nova_regra_com_titulo_de_edicao(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "gerente/regra_desconto_form.html")
        self.assertContains(response, "Editar regra de desconto")
        form = response.context["form"]
        self.assertEqual(form["categoria"].value(), self.categoria.pk)
        self.assertEqual(form["percentual"].value(), self.regra.percentual)
        self.assertEqual(form["dias_para_vencimento"].value(), 10)

    def test_listagem_exibe_botao_editar(self):
        response = self.client.get(self.list_url)
        self.assertContains(
            response,
            reverse("gerente:regra_desconto_update", args=[self.regra.pk]),
        )

    def test_edicao_valida_atualiza_regra(self):
        dados = self._dados(self.regra)
        dados["percentual"] = 40
        dados["dias_para_vencimento"] = 7

        response = self.client.post(self.url, dados)

        self.assertRedirects(response, self.list_url)
        self.regra.refresh_from_db()
        self.assertEqual(self.regra.percentual, 40)
        self.assertEqual(self.regra.dias_para_vencimento, 7)
        self.assertEqual(self.regra.categoria, self.categoria)

    def test_edicao_sem_alteracao_nao_gera_falso_positivo_de_duplicidade(self):
        response = self.client.post(self.url, self._dados(self.regra))

        self.assertRedirects(response, self.list_url)
        self.assertEqual(RegraDesconto.objects.count(), 1)
        self.regra.refresh_from_db()
        self.assertEqual(self.regra.percentual, 25)

    def test_edicao_para_combinacao_de_regra_existente_e_bloqueada(self):
        outra = RegraDesconto.objects.create(
            categoria=self.outra_categoria, percentual=50, dias_para_vencimento=5
        )
        dados = self._dados(outra)

        response = self.client.post(self.url, dados)

        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            None,
            "Essa regra já existe (mesma categoria, percentual e dias).",
        )
        self.regra.refresh_from_db()
        self.assertEqual(self.regra.categoria, self.categoria)
        self.assertEqual(self.regra.percentual, 25)
        self.assertEqual(self.regra.dias_para_vencimento, 10)
        self.assertEqual(RegraDesconto.objects.count(), 2)

    def test_criacao_de_regra_duplicada_e_bloqueada(self):
        dados = self._dados(self.regra)

        response = self.client.post(self.create_url, dados)

        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            None,
            "Essa regra já existe (mesma categoria, percentual e dias).",
        )
        self.assertEqual(RegraDesconto.objects.count(), 1)

    def test_mensagem_de_duplicidade_aparece_inline_no_form(self):
        response = self.client.post(self.create_url, self._dados(self.regra))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Essa regra já existe")
        # o erro padrão do unique_together do model não deve aparecer junto
        self.assertNotContains(response, "Regra de desconto com este Categoria")

    def test_mensagem_de_sucesso_apos_edicao(self):
        dados = self._dados(self.regra)
        dados["percentual"] = 40

        response = self.client.post(self.url, dados, follow=True)

        self.assertContains(response, "Regra de desconto atualizada com sucesso.")


class RegraDescontoEdicaoSeveridadeTests(TestCase):
    """
    A edição não altera a lógica de aplicação: entre as regras válidas da
    categoria, vale sempre a de maior percentual (recalculado a cada consulta).
    """

    def setUp(self):
        self.categoria = Categoria.objects.create(
            nome="Frios", dias_atencao=15, dias_critico=5
        )
        self.produto = Produto.objects.create(
            nome="Iogurte", categoria=self.categoria, preco_venda=10.0
        )
        self.usuario = Usuario.objects.create_user(
            username="gerente1",
            password="senha-teste-123",
            cpf="22222222222",
            tipo_funcionario=Usuario.TipoFuncionario.GERENTE,
        )
        self.client.force_login(self.usuario)

    def _criar_lote(self, dias_restantes):
        return Lote.objects.create(
            produto=self.produto,
            quantidade=10,
            custo_unitario_compra=3.5,
            data_validade=timezone.now() + timedelta(days=dias_restantes),
        )

    def test_regra_editada_passa_a_valer_como_mais_severa(self):
        regra_menor = RegraDesconto.objects.create(
            categoria=self.categoria, percentual=25, dias_para_vencimento=10
        )
        RegraDesconto.objects.create(
            categoria=self.categoria, percentual=50, dias_para_vencimento=5
        )
        lote = self._criar_lote(dias_restantes=5)

        self.assertEqual(lote.regra_desconto_aplicavel().percentual, 50)
        self.assertEqual(lote.preco_sugerido_desconto, 5.0)

        url = reverse("gerente:regra_desconto_update", args=[regra_menor.pk])
        self.client.post(
            url,
            {
                "categoria": self.categoria.pk,
                "percentual": 60,
                "dias_para_vencimento": 10,
            },
        )

        lote = self._criar_lote(dias_restantes=5)
        regra_aplicavel = lote.regra_desconto_aplicavel()
        self.assertEqual(regra_aplicavel.percentual, 60)
        self.assertEqual(regra_aplicavel.pk, regra_menor.pk)
        self.assertEqual(lote.preco_sugerido_desconto, 4.0)

    def test_apenas_uma_regra_e_aplicada_e_eh_a_de_maior_percentual(self):
        RegraDesconto.objects.create(
            categoria=self.categoria, percentual=20, dias_para_vencimento=15
        )
        regra_severa = RegraDesconto.objects.create(
            categoria=self.categoria, percentual=45, dias_para_vencimento=8
        )
        lote = self._criar_lote(dias_restantes=8)

        regra_aplicavel = lote.regra_desconto_aplicavel()
        self.assertEqual(regra_aplicavel.pk, regra_severa.pk)
        self.assertEqual(lote.preco_sugerido_desconto, 5.5)

