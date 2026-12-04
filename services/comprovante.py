from __future__ import annotations

import html
from datetime import datetime
from zoneinfo import ZoneInfo

from db.connection import query_df

LOJA = "Selaria Horizonte"
LOJA_SUB = "Selaria e arreios para cavalo"
_FUSO = ZoneInfo("America/Recife")


def _brl(valor) -> str:
    inteiro, frac = f"{abs(float(valor)):.2f}".split(".")
    sinal = "-" if float(valor) < 0 else ""
    return f"{sinal}R$ {int(inteiro):,}".replace(",", ".") + f",{frac}"


def _qtd(valor) -> str:
    v = float(valor)
    return str(int(v)) if v.is_integer() else f"{v:.3f}".rstrip("0").rstrip(".").replace(".", ",")


def _data(valor) -> str:
    try:
        return valor.strftime("%d/%m/%Y")
    except (AttributeError, ValueError):  # None ou NaT
        return "—"


def _e(valor) -> str:
    if valor is None or (isinstance(valor, float) and valor != valor):
        return "—"
    return html.escape(str(valor)) or "—"


def _endereco(r) -> str:
    partes = [r.get("logradouro"), r.get("numero"), r.get("bairro")]
    linha1 = ", ".join(str(p) for p in partes if p and str(p) != "nan")
    cidade = " / ".join(str(p) for p in (r.get("cidade"), r.get("estado")) if p and str(p) != "nan")
    return " — ".join(p for p in (linha1, cidade) if p) or "—"


_CSS = """
:root { --bg:#0D1320; --surface:#151D2C; --ink:#E7EBF2; --muted:#A9B4C7; --line:#253247;
        --brass:#C9A24A; --cognac:#E3A86C; }
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
       font: 14px/1.5 'IBM Plex Sans', system-ui, sans-serif; }
.doc { max-width: 760px; margin: 24px auto; padding: 32px; background: var(--surface);
       border: 1px solid var(--line); border-radius: 10px; }
header { display:flex; justify-content:space-between; align-items:flex-start; gap:16px;
         padding-bottom:16px; border-bottom: 2px dashed var(--brass); }
h1 { font-family:'Zilla Slab', Georgia, serif; font-size:26px; margin:0; color:var(--cognac); }
.sub { color:var(--muted); margin:2px 0 0; }
.num { text-align:right; }
.num strong { display:block; font-size:18px; }
.num span { color:var(--muted); font-size:12px; text-transform:uppercase; letter-spacing:.06em; }
section { margin-top: 20px; }
h2 { font-size:12px; text-transform:uppercase; letter-spacing:.08em; color:var(--brass); margin:0 0 6px; }
.grid { display:grid; grid-template-columns: 1fr 1fr; gap: 4px 24px; }
.grid div span { color:var(--muted); }
table { width:100%; border-collapse: collapse; margin-top: 6px; font-variant-numeric: tabular-nums; }
th, td { padding: 8px 6px; border-bottom: 1px solid var(--line); text-align:left; }
th { color:var(--muted); font-weight:500; font-size:12px; }
td.n, th.n { text-align:right; }
.total { display:flex; justify-content:flex-end; gap: 24px; margin-top: 12px; font-size: 16px; }
.total strong { font-size: 20px; color: var(--cognac); }
footer { margin-top: 28px; color: var(--muted); font-size: 12px; text-align:center; }
.print { text-align:center; margin: 16px; }
.print button { background:#B4692C; color:#fff; border:0; border-radius:6px; padding:8px 18px;
                font: inherit; cursor:pointer; }
@media print {
  :root { --bg:#fff; --surface:#fff; --ink:#111; --muted:#555; --line:#ccc; --brass:#8a6a1e; --cognac:#7a3f12; }
  .doc { border:0; margin:0; max-width:none; }
  .print { display:none; }
}
"""


def _pagina(titulo: str, numero: str, rotulo: str, corpo: str) -> str:
    emitido = datetime.now(_FUSO).strftime("%d/%m/%Y %H:%M")
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=Zilla+Slab:wght@600&display=swap">
<style>{_CSS}</style></head>
<body>
<div class="print"><button onclick="window.print()">Imprimir ou salvar em PDF</button></div>
<main class="doc">
<header>
  <div><h1>{LOJA}</h1><p class="sub">{LOJA_SUB}</p></div>
  <div class="num"><span>{html.escape(rotulo)}</span><strong>{html.escape(numero)}</strong></div>
</header>
{corpo}
<footer>Documento sem valor fiscal · emitido em {emitido}</footer>
</main></body></html>"""


def _tabela_itens(itens) -> str:
    linhas = "".join(
        f"<tr><td>{_e(r['produto'])}</td><td class='n'>{_qtd(r['quantidade'])}</td>"
        f"<td class='n'>{_brl(r['preco_unitario'])}</td><td class='n'>{_brl(r['subtotal'])}</td></tr>"
        for _, r in itens.iterrows()
    )
    return (
        "<table><thead><tr><th>Produto</th><th class='n'>Qtd</th>"
        "<th class='n'>Preço unit.</th><th class='n'>Subtotal</th></tr></thead>"
        f"<tbody>{linhas}</tbody></table>"
    )


def _bloco_cliente(r) -> str:
    return f"""<section><h2>Cliente</h2><div class="grid">
  <div><span>Nome:</span> {_e(r['cliente'])}</div>
  <div><span>CPF/CNPJ:</span> {_e(r.get('documento'))}</div>
  <div><span>Telefone:</span> {_e(r.get('telefone'))}</div>
  <div><span>Endereço:</span> {html.escape(_endereco(r))}</div>
</div></section>"""


def _bloco_pagamento(conta) -> str:
    if conta.empty:
        return ""
    c = conta.iloc[0]
    situacao = "Recebido em " + _data(c["data_recebimento"]) if c["status"] == "Pago" else (
        "Cancelado" if c["status"] == "Cancelado" else "Em aberto"
    )
    return f"""<section><h2>Pagamento</h2><div class="grid">
  <div><span>Vencimento:</span> {_data(c['vencimento'])}</div>
  <div><span>Situação:</span> {html.escape(situacao)}</div>
</div></section>"""


def comprovante_venda(venda_id: str) -> tuple[str, str]:
    """Devolve (nome_do_arquivo, html). Só para vendas confirmadas."""
    df = query_df(
        """
        SELECT v.numero, v.status, v.tipo_venda, v.data_venda, v.valor_total, v.observacoes,
               c.nome AS cliente, c.documento, c.telefone, c.logradouro, c.numero AS num_end,
               c.bairro, c.cidade, c.estado
        FROM vendas v JOIN clientes c ON c.id = v.cliente_id
        WHERE v.id = %s
        """,
        (venda_id,),
    )
    if df.empty:
        raise ValueError("Venda não encontrada.")
    v = df.iloc[0].to_dict()
    if v["status"] != "Confirmada":
        raise ValueError("O comprovante só é emitido para vendas confirmadas.")
    itens = query_df(
        """
        SELECT p.nome AS produto, i.quantidade, i.preco_unitario, i.subtotal
        FROM venda_itens i JOIN produtos p ON p.id = i.produto_id
        WHERE i.venda_id = %s ORDER BY p.nome
        """,
        (venda_id,),
    )
    conta = query_df(
        "SELECT vencimento, status, data_recebimento FROM contas_receber WHERE venda_id = %s",
        (venda_id,),
    )
    cliente = dict(v, numero=v["num_end"])
    obs = f"<section><h2>Observações</h2><p>{_e(v['observacoes'])}</p></section>" if (
        v.get("observacoes") and str(v["observacoes"]) != "nan"
    ) else ""
    corpo = f"""<section><div class="grid">
  <div><span>Data da venda:</span> {_data(v['data_venda'])}</div>
  <div><span>Tipo:</span> {_e(v['tipo_venda'])}</div>
</div></section>
{_bloco_cliente(cliente)}
<section><h2>Itens</h2>{_tabela_itens(itens)}
<div class="total"><span>Total</span><strong>{_brl(v['valor_total'])}</strong></div></section>
{_bloco_pagamento(conta)}
{obs}"""
    numero = str(v["numero"])
    return f"comprovante-{numero}.html", _pagina(f"Comprovante {numero}", numero, "Comprovante de venda", corpo)


def comprovante_ordem(ordem_id: str) -> tuple[str, str]:
    """Devolve (nome_do_arquivo, html). Só para OS finalizadas."""
    df = query_df(
        """
        SELECT o.numero, o.status, o.tipo_servico, o.descricao, o.data_abertura,
               o.data_finalizacao, o.valor_mao_obra, o.valor_pecas, o.valor_total, o.observacoes,
               c.nome AS cliente, c.documento, c.telefone, c.logradouro, c.numero AS num_end,
               c.bairro, c.cidade, c.estado
        FROM ordens_servico o JOIN clientes c ON c.id = o.cliente_id
        WHERE o.id = %s
        """,
        (ordem_id,),
    )
    if df.empty:
        raise ValueError("OS não encontrada.")
    o = df.iloc[0].to_dict()
    if o["status"] != "Finalizada":
        raise ValueError("O comprovante só é emitido para OS finalizadas.")
    itens = query_df(
        """
        SELECT p.nome AS produto, i.quantidade, i.preco_unitario, i.subtotal
        FROM ordem_servico_itens i JOIN produtos p ON p.id = i.produto_id
        WHERE i.ordem_id = %s ORDER BY p.nome
        """,
        (ordem_id,),
    )
    conta = query_df(
        "SELECT vencimento, status, data_recebimento FROM contas_receber WHERE ordem_id = %s",
        (ordem_id,),
    )
    cliente = dict(o, numero=o["num_end"])
    pecas = _tabela_itens(itens) if not itens.empty else "<p class='sub'>Sem peças.</p>"
    corpo = f"""<section><div class="grid">
  <div><span>Serviço:</span> {_e(o['tipo_servico'])}</div>
  <div><span>Abertura:</span> {_data(o['data_abertura'])}</div>
  <div><span>Finalização:</span> {_data(o['data_finalizacao'])}</div>
</div><p>{_e(o['descricao'])}</p></section>
{_bloco_cliente(cliente)}
<section><h2>Peças</h2>{pecas}
<div class="total"><span>Mão de obra</span><span>{_brl(o['valor_mao_obra'])}</span></div>
<div class="total"><span>Peças</span><span>{_brl(o['valor_pecas'])}</span></div>
<div class="total"><span>Total</span><strong>{_brl(o['valor_total'])}</strong></div></section>
{_bloco_pagamento(conta)}"""
    numero = str(o["numero"])
    return f"comprovante-{numero}.html", _pagina(f"Comprovante {numero}", numero, "Ordem de serviço", corpo)
