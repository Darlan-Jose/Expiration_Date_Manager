from django.contrib import admin

from .models import Categoria, Produto


class SoftDeleteAdminMixin:
    """
    Faz o Admin (tela do ADMIN) enxergar TODOS os registros, inclusive os
    soft-deletados pelo Gerente, e adiciona ações para restaurar ou excluir
    de verdade — sem depender do comportamento padrão de "Delete" do Django
    (que aqui está sobrescrito no model para ser soft delete).
    """

    def get_queryset(self, request):
        qs = self.model.all_objects.get_queryset()
        ordering = self.get_ordering(request)
        if ordering:
            qs = qs.order_by(*ordering)
        return qs

    @admin.display(boolean=True, description="Excluído?")
    def excluido(self, obj):
        return obj.esta_excluido

    @admin.action(description="Restaurar selecionados (desfaz a exclusão)")
    def restaurar_selecionados(self, request, queryset):
        atualizados = 0
        for obj in queryset:
            if obj.esta_excluido:
                obj.restore()
                atualizados += 1
        self.message_user(request, f"{atualizados} registro(s) restaurado(s).")

    @admin.action(description="Excluir DEFINITIVAMENTE (irreversível, remove do banco)")
    def excluir_definitivamente(self, request, queryset):
        total = queryset.count()
        for obj in queryset:
            obj.hard_delete()
        self.message_user(
            request,
            f"{total} registro(s) removido(s) permanentemente do banco.",
            level="warning",
        )

    actions = ["restaurar_selecionados", "excluir_definitivamente"]


@admin.register(Categoria)
class CategoriaAdmin(SoftDeleteAdminMixin, admin.ModelAdmin):
    list_display = ("nome", "dias_atencao", "dias_critico", "excluido")
    search_fields = ("nome",)


@admin.register(Produto)
class ProdutoAdmin(SoftDeleteAdminMixin, admin.ModelAdmin):
    list_display = (
        "nome",
        "categoria",
        "lote",
        "valor",
        "data_validade",
        "nivel_vencimento",
        "codigo_barra",
        "excluido",
    )
    list_filter = ("categoria", "nivel_vencimento", "deletado_em")
    search_fields = ("nome", "codigo_barra", "lote")
    autocomplete_fields = ("categoria",)
    date_hierarchy = "data_validade"
    readonly_fields = ("data_cadastro",)
