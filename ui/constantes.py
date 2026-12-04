from __future__ import annotations

from collections import Counter

SITUACAO = ("Ativos", "Todos", "Inativos")
STATUS_MOV = ("Todos", "Rascunho", "Confirmada", "Cancelada")
# Na venda, o rascunho é o orçamento apresentado ao cliente.
STATUS_VENDA = ("Todos", "Orçamento", "Confirmada", "Cancelada")
STATUS_OS = ("Todos", "Aberta", "Em andamento", "Finalizada", "Cancelada")
STATUS_FIN = ("Todos", "Aberto", "Pago", "Cancelado")

_SITUACAO = {"Ativos": "ativos", "Todos": "todos", "Inativos": "inativos"}
_STATUS_MOV = {
    "Todos": "todos",
    "Rascunho": "Rascunho",
    "Confirmada": "Confirmada",
    "Cancelada": "Cancelada",
}
_STATUS_VENDA = {
    "Todos": "todos",
    "Orçamento": "Rascunho",
    "Confirmada": "Confirmada",
    "Cancelada": "Cancelada",
}
_STATUS_OS = {
    "Todos": "todos",
    "Aberta": "Aberta",
    "Em andamento": "Em_andamento",
    "Finalizada": "Finalizada",
    "Cancelada": "Cancelada",
}
_STATUS_FIN = {
    "Todos": "todos",
    "Aberto": "Aberto",
    "Pago": "Pago",
    "Cancelado": "Cancelado",
}

CATEGORIA_LABEL = {
    "Espora": "Espora",
    "Sela": "Sela",
    "Conjunto": "Conjunto",
    "Forro": "Forro",
    "Ferragem": "Ferragem",
    "Loro": "Loro",
    "Luva": "Luva",
    "Cabecada": "Cabeçada",
}
TIPO_SERVICO_LABEL = {
    "Ajuste": "Ajuste",
    "Conserto": "Conserto",
    "Reforma": "Reforma",
    "Outro": "Outro",
}
TIPO_VENDA_LABEL = {
    "Atacado": "Atacado",
    "Revenda": "Revenda",
}
_STATUS_LABEL = {
    "Rascunho": "Rascunho",
    "Confirmada": "Confirmada",
    "Cancelada": "Cancelada",
    "Aberta": "Aberta",
    "Em_andamento": "Em andamento",
    "Finalizada": "Finalizada",
    "Aberto": "Aberto",
    "Pago": "Pago",
    "Cancelado": "Cancelado",
}
_MOVIMENTO_LABEL = {"Entrada": "Entrada", "Saida": "Saída"}
_ORIGEM_LABEL = {
    "Compra": "Compra",
    "Venda": "Venda",
    "Ordem_servico": "Ordem de serviço",
    "Ajuste_manual": "Ajuste manual",
}
CODE_MAPS = {
    "status": _STATUS_LABEL,
    "status_venda": {**_STATUS_LABEL, "Rascunho": "Orçamento"},
    "categoria": CATEGORIA_LABEL,
    "tipo_servico": TIPO_SERVICO_LABEL,
    "tipo_venda": TIPO_VENDA_LABEL,
    "movimento": _MOVIMENTO_LABEL,
    "origem": _ORIGEM_LABEL,
}

UFS = (
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
)

COLS_PESSOA = [
    ("nome", "Nome", "text"),
    ("documento", "Documento", "text"),
    ("telefone", "Telefone", "text"),
    ("telefone", "WhatsApp", "whatsapp"),
    ("email", "E-mail", "text"),
    ("cidade", "Cidade", "text"),
    ("estado", "UF", "text"),
    ("ativo", "Ativo", "bool"),
]
COLS_PRODUTO = [
    ("foto_path", "Foto", "image"),
    ("nome", "Nome", "text"),
    ("categoria", "Categoria", "categoria"),
    ("unidade", "Unidade", "text"),
    ("preco_custo", "Preço de custo", "money"),
    ("preco_atacado", "Preço atacado", "money"),
    ("preco_revenda", "Preço revenda", "money"),
    ("estoque_atual", "Estoque", "qty"),
    ("estoque_minimo", "Mínimo", "qty"),
    ("ativo", "Ativo", "bool"),
]
COLS_COMPRA = [
    ("numero", "Número", "text"),
    ("fornecedor", "Fornecedor", "text"),
    ("status", "Status", "status"),
    ("data_compra", "Data", "date"),
    ("valor_total", "Total", "money"),
    ("observacoes", "Observações", "text"),
]
COLS_VENDA = [
    ("numero", "Número", "text"),
    ("cliente", "Cliente", "text"),
    ("tipo_venda", "Tipo", "tipo_venda"),
    ("status", "Status", "status_venda"),
    ("data_venda", "Data", "date"),
    ("valor_total", "Total", "money"),
    ("observacoes", "Observações", "text"),
]
COLS_OS = [
    ("numero", "Número", "text"),
    ("cliente", "Cliente", "text"),
    ("tipo_servico", "Serviço", "tipo_servico"),
    ("status", "Status", "status"),
    ("data_abertura", "Abertura", "date"),
    ("data_finalizacao", "Finalização", "date"),
    ("valor_total", "Total", "money"),
]
COLS_OS_HOME = [
    ("numero", "Número", "text"),
    ("cliente", "Cliente", "text"),
    ("tipo_servico", "Serviço", "tipo_servico"),
    ("status", "Status", "status"),
    ("data_abertura", "Abertura", "date"),
    ("valor_total", "Total", "money"),
]
COLS_SALDO = [
    ("foto_path", "Foto", "image"),
    ("nome", "Produto", "text"),
    ("categoria", "Categoria", "categoria"),
    ("unidade", "Unidade", "text"),
    ("localizacao", "Local", "text"),
    ("estoque_atual", "Estoque", "qty"),
    ("estoque_minimo", "Mínimo", "qty"),
    ("abaixo_minimo", "Abaixo do mínimo", "bool"),
    ("preco_custo", "Preço de custo", "money"),
    ("preco_atacado", "Preço atacado", "money"),
    ("preco_revenda", "Preço revenda", "money"),
]
COLS_SALDO_HOME = [
    ("nome", "Produto", "text"),
    ("categoria", "Categoria", "categoria"),
    ("estoque_atual", "Estoque", "qty"),
    ("estoque_minimo", "Mínimo", "qty"),
]
COLS_HIST = [
    ("created_at", "Quando", "datetime"),
    ("produto", "Produto", "text"),
    ("tipo", "Movimento", "movimento"),
    ("origem", "Origem", "origem"),
    ("quantidade", "Quantidade", "qty"),
    ("saldo_apos", "Saldo depois", "qty"),
    ("observacao", "Observação", "text"),
    ("usuario_email", "Usuário", "text"),
]
COLS_PAGAR = [
    ("descricao", "Descrição", "text"),
    ("categoria", "Categoria", "text"),
    ("fornecedor", "Fornecedor", "text"),
    ("compra", "Compra", "text"),
    ("valor", "Valor", "money"),
    ("vencimento", "Vencimento", "date"),
    ("vencida", "Vencida", "bool"),
    ("status", "Status", "status"),
    ("data_pagamento", "Pagamento", "date"),
]
COLS_RECEBER = [
    ("descricao", "Descrição", "text"),
    ("categoria", "Categoria", "text"),
    ("cliente", "Cliente", "text"),
    ("venda", "Venda", "text"),
    ("ordem_servico", "Ordem de serviço", "text"),
    ("valor", "Valor", "money"),
    ("vencimento", "Vencimento", "date"),
    ("vencida", "Vencida", "bool"),
    ("status", "Status", "status"),
    ("data_recebimento", "Recebimento", "date"),
]
COLS_FLUXO = [
    ("periodo", "Período", "date"),
    ("entradas", "Entradas", "money"),
    ("saidas", "Saídas", "money"),
    ("saldo", "Saldo do período", "money"),
    ("saldo_acumulado", "Saldo acumulado", "money"),
    ("entradas_previstas", "A receber (aberto)", "money"),
    ("saidas_previstas", "A pagar (aberto)", "money"),
]
COLS_CAIXA_CATEGORIA = [
    ("tipo", "Movimento", "movimento"),
    ("categoria", "Categoria", "text"),
    ("valor", "Total", "money"),
    ("lancamentos", "Lançamentos", "text"),
]
COLS_CAIXA_MOV = [
    ("data", "Data", "date"),
    ("tipo", "Movimento", "movimento"),
    ("categoria", "Categoria", "text"),
    ("descricao", "Descrição", "text"),
    ("valor", "Valor", "money"),
]
COLS_EVENTOS = [
    ("created_at", "Quando", "datetime"),
    ("acao", "Ação", "text"),
    ("status_novo", "Status", "status"),
    ("detalhes_txt", "Detalhes", "text"),
    ("usuario_email", "Usuário", "text"),
]
COLS_ITEM = [
    ("produto", "Produto", "text"),
    ("quantidade", "Qtd", "qty"),
    ("preco_unitario", "Preço unitário", "money"),
    ("subtotal", "Subtotal", "money"),
]

NAV_PAGES: list[str] = [
    "Início",
    "Cadastro",
    "Compras",
    "Vendas",
    "Operacional",
    "Estoque",
    "Financeiro",
]


def situacao_codigo(label: str) -> str:
    return _SITUACAO[label]


def status_mov_codigo(label: str) -> str:
    return _STATUS_MOV[label]


def status_venda_codigo(label: str) -> str:
    return _STATUS_VENDA[label]


def status_os_codigo(label: str) -> str:
    return _STATUS_OS[label]


def status_fin_codigo(label: str) -> str:
    return _STATUS_FIN[label]


def labels_de(codigos: list[str], mapping: dict[str, str]) -> list[str]:
    return [mapping.get(str(c), str(c)) for c in codigos]


def codigo_de(label: str, mapping: dict[str, str]) -> str:
    inverso = {v: k for k, v in mapping.items()}
    return inverso.get(label, label)


def mapa_rotulos(pares: list[tuple[str, str]]) -> dict[str, str]:
    contagem = Counter(rotulo for rotulo, _ in pares)
    vistos: Counter[str] = Counter()
    mapa: dict[str, str] = {}
    for rotulo, ident in pares:
        if contagem[rotulo] > 1:
            vistos[rotulo] += 1
            rotulo = f"{rotulo} ({vistos[rotulo]})"
        mapa[rotulo] = ident
    return mapa
