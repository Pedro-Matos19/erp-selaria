
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import tomllib
import uuid
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg2
import psycopg2.extras

FUSO = ZoneInfo("America/Recife")
DONO = "selaria@gmail.com"
BALCAO = "balcao@selariahorizonte.com.br"
OFICINA = "oficina@selariahorizonte.com.br"
USUARIOS = [(DONO, "Proprietário"), (BALCAO, "Balcão"), (OFICINA, "Oficina")]

# Vaquejadas concentram a demanda entre agosto e janeiro; dezembro tem festas.
SAZONALIDADE = {1: 1.10, 2: 0.80, 3: 0.80, 4: 0.85, 5: 0.90, 6: 1.00,
                7: 1.05, 8: 1.25, 9: 1.35, 10: 1.30, 11: 1.20, 12: 1.40}
DIA_SEMANA = {0: 0.8, 1: 0.9, 2: 1.0, 3: 1.0, 4: 1.15, 5: 1.45, 6: 0.0}  # domingo fechado

CLIENTES_EXTRAS = [
    ("Antônio Ferreira Lima", "Arcoverde", "PE", False),
    ("José Bezerra Neto", "Pesqueira", "PE", False),
    ("Francisca Souza", "Caruaru", "PE", False),
    ("Haras Boa Vista", "Garanhuns", "PE", True),
    ("Parque de Vaquejada Serra Verde", "Serra Talhada", "PE", True),
    ("Casa do Vaqueiro Agreste", "Lajedo", "PE", True),
    ("Severino Alves", "Belo Jardim", "PE", False),
    ("Luiz Gonzaga Torres", "Sertânia", "PE", False),
    ("Raimundo Nonato Silva", "Custódia", "PE", False),
    ("Selaria Sertão Forte", "Campina Grande", "PB", True),
    ("Agropecuária Vale do Ipojuca", "Gravatá", "PE", True),
    ("Josefa Maria Santos", "Bezerros", "PE", False),
    ("Cícero Romão Araújo", "Juazeiro do Norte", "CE", False),
    ("Manoel Pereira Costa", "Palmeira dos Índios", "AL", False),
    ("Vaqueiros Unidos de Surubim", "Surubim", "PE", True),
    ("Expedito Barros", "Águas Belas", "PE", False),
    ("Rita de Cássia Moura", "São Bento do Una", "PE", False),
]
CLIENTES_SEED = {
    "João Cavalcante", "Maria das Dores", "Pedro Arreiro", "Ana Maria",
    "Carlos das Esporas", "Fernanda Cunha", "Rafael Matos", "Juliana Prado",
}

FORNECEDOR_POR_CATEGORIA = {
    "Sela": "Couro Nordeste", "Cabecada": "Couro Nordeste", "Loro": "Couro Nordeste",
    "Luva": "Couro Nordeste", "Ferragem": "Metalurgica", "Espora": "Metalurgica",
    "Conjunto": "Fibras e Mantas", "Forro": "Fibras e Mantas",
}

SERVICOS = {
    "Ajuste": (["Ajuste de sela ao lombo do animal", "Ajuste de loros e estribos",
                "Ajuste de cabeçada e focinheira"], (60, 160), 0.25),
    "Conserto": (["Costura de sela rasgada", "Troca de fivelas e argolas",
                  "Conserto de rédea e cabeçada", "Troca de queixeira e bridão"], (90, 260), 0.6),
    "Reforma": (["Reforma completa de sela", "Troca de forro da sela",
                 "Recapeamento do assento"], (250, 650), 0.5),
    "Outro": (["Limpeza e hidratação do couro", "Gravação de iniciais na sela"], (50, 140), 0.1),
}
PECAS_OS = ["Queixeira", "Bridão", "Forro oval", "Bridia", "Cortadeira", "Cabeçada"]

DESPESAS_FIXAS = [
    # (dia, categoria, descrição, valor_base, variação)
    (5, "Aluguel", "Aluguel da loja", 2500.0, 0.0),
    (5, "Salários", "Folha de pagamento", 3600.0, 0.0),
    (10, "Energia e água", "Energia e água", 430.0, 0.18),
    (15, "Marketing", "Impulsionamento em redes sociais", 250.0, 0.4),
]


def _ts(dia: date, minutos: int) -> datetime:
    return datetime.combine(dia, time(8, 0), FUSO) + timedelta(minutes=minutos)


def _cpf(rng: random.Random) -> str:
    n = [rng.randint(0, 9) for _ in range(9)]
    for peso in (10, 11):
        soma = sum(d * (peso - i) for i, d in enumerate(n))
        dv = (soma * 10) % 11
        n.append(0 if dv == 10 else dv)
    s = "".join(map(str, n))
    return f"{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}"


def _cnpj(rng: random.Random) -> str:
    n = [rng.randint(0, 9) for _ in range(8)] + [0, 0, 0, 1]
    for pesos in ([5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]):
        r = sum(d * p for d, p in zip(n, pesos)) % 11
        n.append(0 if r < 2 else 11 - r)
    s = "".join(map(str, n))
    return f"{s[:2]}.{s[2:5]}.{s[5:8]}/{s[8:12]}-{s[12:]}"


class Simulacao:
    def __init__(self, cur, rng: random.Random, inicio: date, fim: date):
        self.cur, self.rng, self.inicio, self.fim = cur, rng, inicio, fim
        self.linhas: dict[str, list[tuple]] = defaultdict(list)
        self.numeros: dict[str, int] = defaultdict(int)
        self.estoque: dict[str, float] = {}
        self.pendente: dict[str, float] = defaultdict(float)
        self.custo: dict[str, float] = {}
        self.agenda: dict[date, list] = defaultdict(list)
        self.relogio: dict[date, int] = defaultdict(int)

    def agora(self, dia: date) -> datetime:
        self.relogio[dia] += self.rng.randint(4, 35)
        return _ts(dia, min(self.relogio[dia], 600))

    def numero(self, sigla: str, dia: date) -> str:
        chave = f"{sigla}-{dia.year}"
        self.numeros[chave] += 1
        return f"{chave}-{self.numeros[chave]:03d}"

    def evento(self, entidade, ent_id, acao, ref, de, para, detalhes, usuario, quando):
        self.linhas["historico_eventos"].append((
            str(uuid.uuid4()), entidade, ent_id, ref, acao, de, para,
            json.dumps(detalhes, ensure_ascii=False, default=str) if detalhes else None,
            usuario, quando,
        ))

    def fator_preco(self, dia: date) -> float:
        meses = (self.fim.year - dia.year) * 12 + (self.fim.month - dia.month)
        return 1 - 0.006 * meses

    def movimentar(self, pid, tipo, origem, origem_id, qtd, obs, usuario, quando):
        saldo = self.estoque[pid] + (qtd if tipo == "Entrada" else -qtd)
        assert saldo >= -1e-9, (pid, saldo)
        self.estoque[pid] = saldo
        self.linhas["estoque_movimentacoes"].append((
            str(uuid.uuid4()), pid, tipo, origem, origem_id, qtd, saldo, obs, usuario, quando,
        ))

    def baixa(self, venc: date, atraso_prob: float, inadimplencia: float) -> date | None:
        r = self.rng.random()
        if r < inadimplencia:
            return None
        if r < inadimplencia + atraso_prob:
            data = venc + timedelta(days=self.rng.randint(2, 28))
        else:
            data = venc - timedelta(days=self.rng.randint(0, 4))
        return data if data <= self.fim else None

    def conta_receber(self, cliente, venda_id, ordem_id, desc, cat, valor, emissao, venc,
                      atraso, inad, usuario, ref):
        cid = str(uuid.uuid4())
        criado = _ts(emissao, 600)
        pago = self.baixa(venc, atraso, inad)
        status = "Pago" if pago else "Aberto"
        if pago and pago < emissao:
            pago = emissao
        self.linhas["contas_receber"].append((
            cid, cliente, venda_id, ordem_id, desc, cat, round(valor, 2), venc, status, pago,
            usuario, criado, _ts(pago, 560) if pago else criado,
        ))
        acao = "Gerada" if (venda_id or ordem_id) else "Lançada"
        self.evento("conta_receber", cid, acao, ref, None, "Aberto",
                    {"valor": round(valor, 2), "vencimento": venc, "categoria": cat}, usuario, criado)
        if pago:
            self.evento("conta_receber", cid, "Recebida", desc, "Aberto", "Pago",
                        {"valor": round(valor, 2), "data": pago,
                         "dias_atraso": max((pago - venc).days, 0)}, DONO, _ts(pago, 560))

    def conta_pagar(self, fornecedor, compra_id, desc, cat, valor, emissao, venc, ref,
                    atraso=0.08, inad=0.0):
        cid = str(uuid.uuid4())
        criado = _ts(emissao, 590)
        pago = self.baixa(venc, atraso, inad)
        if pago and pago < emissao:
            pago = emissao
        status = "Pago" if pago else "Aberto"
        self.linhas["contas_pagar"].append((
            cid, fornecedor, compra_id, desc, cat, round(valor, 2), venc, status, pago,
            DONO, criado, _ts(pago, 550) if pago else criado,
        ))
        acao = "Gerada" if compra_id else "Lançada"
        self.evento("conta_pagar", cid, acao, ref, None, "Aberto",
                    {"valor": round(valor, 2), "vencimento": venc, "categoria": cat}, DONO, criado)
        if pago:
            self.evento("conta_pagar", cid, "Paga", desc, "Aberto", "Pago",
                        {"valor": round(valor, 2), "data": pago,
                         "dias_atraso": max((pago - venc).days, 0)}, DONO, _ts(pago, 550))

    def preparar_cadastros(self):
        cur, rng = self.cur, self.rng
        for email, nome in USUARIOS:
            cur.execute(
                "INSERT INTO usuarios (email, nome) VALUES (%s, %s) ON CONFLICT (email) DO NOTHING",
                (email, nome),
            )
        cur.execute("SELECT nome FROM clientes")
        existentes = {r[0] for r in cur.fetchall()}
        for nome, cidade, uf, atacado in CLIENTES_EXTRAS:
            if nome in existentes:
                continue
            doc = _cnpj(rng) if atacado else _cpf(rng)
            tel = f"87 9{rng.randint(8000, 9999)}-{rng.randint(1000, 9999)}"
            criado = _ts(self.inicio - timedelta(days=rng.randint(5, 60)), 30)
            cur.execute(
                """
                INSERT INTO clientes (nome, documento, telefone, cidade, estado, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (nome, doc, tel, cidade.upper(), uf, criado, criado),
            )
        nomes = CLIENTES_SEED | {c[0] for c in CLIENTES_EXTRAS}
        cur.execute("SELECT id, nome FROM clientes WHERE ativo")
        self.clientes = [(str(i), n) for i, n in cur.fetchall() if n in nomes]
        revendedores = {c[0] for c in CLIENTES_EXTRAS if c[3]} | {"Pedro Arreiro", "Carlos das Esporas"}
        self.atacado = {i for i, n in self.clientes if n in revendedores}
        self.varejo = [i for i, _ in self.clientes if i not in self.atacado]

        cur.execute("SELECT id, nome FROM fornecedores WHERE ativo")
        forn = [(str(i), n) for i, n in cur.fetchall()]
        self.fornecedores = forn

        def fornecedor_de(nome_prod, categoria):
            if nome_prod.lower().startswith(("kit", "selas premium")):
                chave = "Arreios Sul"
            else:
                chave = FORNECEDOR_POR_CATEGORIA.get(categoria, "Couro Nordeste")
            for fid, fnome in forn:
                if fnome.lower().startswith(chave.lower()):
                    return fid
            return forn[0][0]

        cur.execute(
            """SELECT id, nome, categoria, preco_custo, preco_atacado, preco_revenda, estoque_minimo
               FROM produtos WHERE ativo ORDER BY nome"""
        )
        self.produtos = {}
        for pid, nome, cat, custo, atac, rev, minimo in cur.fetchall():
            pid = str(pid)
            minimo = max(float(minimo), 1.0)
            self.produtos[pid] = {
                "nome": nome, "categoria": cat, "custo": float(custo), "atacado": float(atac),
                "revenda": float(rev), "minimo": minimo, "fornecedor": fornecedor_de(nome, cat),
                # itens baratos giram mais; selas e kits saem pouco
                "peso": min(max(600.0 / max(float(rev), 1.0), 0.5), 12.0),
            }
        for p in self.produtos.values():
            if p["nome"] == "Selas premium":
                p["peso"] = 0.25
        self.por_nome = {p["nome"]: pid for pid, p in self.produtos.items()}

    def estoque_inicial(self):
        quando = _ts(self.inicio, 0)
        for pid, p in self.produtos.items():
            self.estoque[pid] = 0.0
            self.custo[pid] = round(p["custo"] * self.fator_preco(self.inicio), 2)
            qtd = float(round(p["minimo"] * 4))
            self.movimentar(pid, "Entrada", "Ajuste_manual", None, qtd, "Estoque inicial", DONO, quando)
        aporte = 30000.0
        cid = str(uuid.uuid4())
        self.linhas["contas_receber"].append((
            cid, None, None, None, "Aporte inicial do proprietário", "Outras receitas", aporte,
            self.inicio, "Pago", self.inicio, DONO, quando, quando,
        ))
        self.evento("conta_receber", cid, "Lançada", "Aporte inicial do proprietário", None, "Aberto",
                    {"valor": aporte, "vencimento": self.inicio, "categoria": "Outras receitas"},
                    DONO, quando)
        self.evento("conta_receber", cid, "Recebida", "Aporte inicial do proprietário", "Aberto",
                    "Pago", {"valor": aporte, "data": self.inicio, "dias_atraso": 0}, DONO, quando)

    def pedido_compra(self, dia: date):
        por_forn = defaultdict(list)
        for pid, p in self.produtos.items():
            projetado = self.estoque[pid] + self.pendente[pid]
            if projetado <= p["minimo"] * 1.5:
                qtd = max(round(p["minimo"] * 4 - projetado), round(p["minimo"] * 2))
                por_forn[p["fornecedor"]].append((pid, float(qtd)))
        for fid, itens in por_forn.items():
            compra_id = str(uuid.uuid4())
            numero = self.numero("CP", dia)
            criado = self.agora(dia)
            linhas, total = [], 0.0
            for pid, qtd in itens:
                preco = round(self.produtos[pid]["custo"] * self.fator_preco(dia)
                              * self.rng.uniform(0.97, 1.04), 2)
                linhas.append((pid, qtd, preco))
                total += qtd * preco
                self.pendente[pid] += qtd
            chegada = dia + timedelta(days=self.rng.randint(2, 6))
            if chegada.weekday() == 6:
                chegada += timedelta(days=1)
            self.evento("compra", compra_id, "Criada", numero, None, "Rascunho",
                        {"valor_total": round(total, 2), "itens": len(linhas)}, DONO, criado)
            registro = {
                "id": compra_id, "fornecedor": fid, "numero": numero, "dia": dia,
                "total": round(total, 2), "itens": linhas, "criado": criado,
            }
            if chegada > self.fim:
                self.gravar_compra(registro, "Rascunho", criado)
            else:
                self.agenda[chegada].append(("receber_compra", registro))

    def gravar_compra(self, c, status, atualizado):
        self.linhas["compras"].append((
            c["id"], c["fornecedor"], c["numero"], status, c["dia"], c["total"], None, DONO,
            c["criado"], atualizado,
        ))
        for pid, qtd, preco in c["itens"]:
            self.linhas["compra_itens"].append((
                str(uuid.uuid4()), c["id"], pid, qtd, preco, round(qtd * preco, 2), c["criado"],
            ))

    def receber_compra(self, dia: date, c):
        quando = self.agora(dia)
        for pid, qtd, preco in c["itens"]:
            self.pendente[pid] -= qtd
            self.custo[pid] = preco
            self.movimentar(pid, "Entrada", "Compra", c["id"], qtd,
                            f"Entrada compra {c['numero']}", DONO, quando)
        self.gravar_compra(c, "Confirmada", quando)
        self.evento("compra", c["id"], "Confirmada", c["numero"], "Rascunho", "Confirmada",
                    {"valor_total": c["total"], "itens": len(c["itens"])}, DONO, quando)
        venc = c["dia"] + timedelta(days=30)
        self.conta_pagar(c["fornecedor"], c["id"], f"Pagamento compra {c['numero']}",
                         "Compra de mercadoria", c["total"], dia, venc, f"Compra {c['numero']}")
        frete = round(c["total"] * self.rng.uniform(0.02, 0.04), 2)
        self.conta_pagar(c["fornecedor"], None, f"Frete compra {c['numero']}", "Frete", frete,
                         dia, dia + timedelta(days=7), f"Frete {c['numero']}")

    def venda(self, dia: date):
        atacado = self.rng.random() < 0.22 and self.atacado
        cliente = self.rng.choice(sorted(self.atacado) if atacado else self.varejo)
        tipo = "Atacado" if atacado else "Revenda"
        pids = list(self.produtos)
        pesos = [self.produtos[p]["peso"] for p in pids]
        n_itens = self.rng.choices([1, 2, 3, 4], [55, 28, 12, 5])[0] + (1 if atacado else 0)
        escolhidos = []
        for pid in self.rng.choices(pids, pesos, k=n_itens):
            if pid in [e[0] for e in escolhidos]:
                continue
            qtd = float(self.rng.randint(2, 6) if atacado else self.rng.choices([1, 2], [80, 20])[0])
            disponivel = self.estoque[pid] - sum(q for p, q, _ in escolhidos if p == pid)
            qtd = min(qtd, disponivel)
            if qtd < 1:
                continue
            base = self.produtos[pid]["atacado" if atacado else "revenda"]
            preco = round(base * self.fator_preco(dia) * self.rng.choice([1, 1, 1, 0.95]), 2)
            escolhidos.append((pid, qtd, preco))
        if not escolhidos:
            return
        venda_id = str(uuid.uuid4())
        numero = self.numero("VD", dia)
        criado = self.agora(dia)
        total = round(sum(q * p for _, q, p in escolhidos), 2)
        self.evento("venda", venda_id, "Orçamento criado", numero, None, "Rascunho",
                    {"valor_total": total, "itens": len(escolhidos), "tipo_venda": tipo},
                    BALCAO, criado)
        r = self.rng.random()
        recente = (self.fim - dia).days <= 4
        if r < 0.05 or (recente and r < 0.35):
            status = "Cancelada" if not recente and r < 0.05 else "Rascunho"
            atualizado = criado
            if status == "Cancelada":
                atualizado = self.agora(dia)
                self.evento("venda", venda_id, "Cancelada", numero, "Rascunho", "Cancelada",
                            {"motivo": self.rng.choice(["Cliente desistiu", "Preço acima do esperado",
                                                        "Comprou em outro lugar"])},
                            BALCAO, atualizado)
        else:
            status = "Confirmada"
            atualizado = self.agora(dia)
            for pid, qtd, _ in escolhidos:
                self.movimentar(pid, "Saida", "Venda", venda_id, qtd, f"Saída venda {numero}",
                                BALCAO, atualizado)
            self.evento("venda", venda_id, "Confirmada", numero, "Rascunho", "Confirmada",
                        {"valor_total": total, "itens": len(escolhidos)}, BALCAO, atualizado)
            prazo = 30 if atacado else 15
            self.conta_receber(
                cliente, venda_id, None, f"Recebimento venda {numero}", "Venda", total, dia,
                dia + timedelta(days=prazo),
                atraso=0.32 if atacado else 0.12, inad=0.06 if atacado else 0.02,
                usuario=BALCAO, ref=f"Venda {numero}",
            )
        self.linhas["vendas"].append((
            venda_id, cliente, numero, tipo, status, dia, total, None, BALCAO, criado, atualizado,
        ))
        for pid, qtd, preco in escolhidos:
            self.linhas["venda_itens"].append((
                str(uuid.uuid4()), venda_id, pid, qtd, preco, round(qtd * preco, 2), criado,
            ))

    def abrir_os(self, dia: date):
        tipo = self.rng.choices(list(SERVICOS), [35, 35, 20, 10])[0]
        descricoes, (mo_min, mo_max), prob_pecas = SERVICOS[tipo]
        cliente = self.rng.choice(self.varejo + sorted(self.atacado))
        mao = float(round(self.rng.uniform(mo_min, mo_max) / 10) * 10)
        pecas = []
        if self.rng.random() < prob_pecas:
            for nome in self.rng.sample(PECAS_OS, self.rng.choice([1, 1, 2])):
                pid = self.por_nome.get(nome)
                if pid:
                    preco = round(self.produtos[pid]["revenda"] * self.fator_preco(dia), 2)
                    pecas.append((pid, 1.0, preco))
        valor_pecas = round(sum(q * p for _, q, p in pecas), 2)
        os_ = {
            "id": str(uuid.uuid4()), "numero": self.numero("OS", dia), "cliente": cliente,
            "tipo": tipo, "descricao": self.rng.choice(descricoes), "abertura": dia,
            "mao": mao, "pecas": pecas, "valor_pecas": valor_pecas,
            "total": round(mao + valor_pecas, 2), "criado": self.agora(dia),
        }
        self.evento("ordem_servico", os_["id"], "Aberta", os_["numero"], None, "Aberta",
                    {"tipo_servico": tipo, "valor_total": os_["total"], "pecas": len(pecas)},
                    OFICINA, os_["criado"])
        duracao = {"Ajuste": (0, 2), "Conserto": (1, 5), "Reforma": (4, 12), "Outro": (0, 3)}[tipo]
        fim_os = dia + timedelta(days=self.rng.randint(*duracao))
        if fim_os.weekday() == 6:
            fim_os += timedelta(days=1)
        if self.rng.random() < 0.04:
            cancel = min(dia + timedelta(days=self.rng.randint(0, 3)), self.fim)
            self.agenda[cancel].append(("cancelar_os", os_))
        elif fim_os > self.fim:
            inicio_trab = dia + timedelta(days=1)
            status = "Em_andamento" if inicio_trab <= self.fim and tipo == "Reforma" else "Aberta"
            atualizado = os_["criado"]
            if status == "Em_andamento":
                atualizado = _ts(inicio_trab, 20)
                self.evento("ordem_servico", os_["id"], "Iniciada", os_["numero"], "Aberta",
                            "Em_andamento", None, OFICINA, atualizado)
            self.gravar_os(os_, status, None, atualizado)
        else:
            self.agenda[fim_os].append(("finalizar_os", os_))

    def gravar_os(self, o, status, finalizacao, atualizado):
        self.linhas["ordens_servico"].append((
            o["id"], o["cliente"], o["numero"], o["tipo"], o["descricao"], status, o["abertura"],
            finalizacao, o["mao"], o["valor_pecas"], o["total"], None, OFICINA, o["criado"], atualizado,
        ))
        for pid, qtd, preco in o["pecas"]:
            self.linhas["ordem_servico_itens"].append((
                str(uuid.uuid4()), o["id"], pid, qtd, preco, round(qtd * preco, 2), o["criado"],
            ))

    def finalizar_os(self, dia: date, o):
        if any(self.estoque[pid] < qtd for pid, qtd, _ in o["pecas"]):
            proximo = dia + timedelta(days=2)
            if proximo <= self.fim:
                self.agenda[proximo].append(("finalizar_os", o))
            else:
                self.gravar_os(o, "Em_andamento", None, o["criado"])
            return
        quando = self.agora(dia)
        status_ant = "Aberta"
        if (dia - o["abertura"]).days >= 1:
            status_ant = "Em_andamento"
            self.evento("ordem_servico", o["id"], "Iniciada", o["numero"], "Aberta", "Em_andamento",
                        None, OFICINA, _ts(o["abertura"] + timedelta(days=1), 10))
        for pid, qtd, _ in o["pecas"]:
            self.movimentar(pid, "Saida", "Ordem_servico", o["id"], qtd, f"Consumo {o['numero']}",
                            OFICINA, quando)
        self.gravar_os(o, "Finalizada", dia, quando)
        self.evento("ordem_servico", o["id"], "Finalizada", o["numero"], status_ant, "Finalizada",
                    {"valor_total": o["total"], "pecas": len(o["pecas"])}, OFICINA, quando)
        self.conta_receber(o["cliente"], None, o["id"], f"Recebimento {o['numero']}", "Serviço",
                           o["total"], dia, dia + timedelta(days=10), atraso=0.10, inad=0.02,
                           usuario=OFICINA, ref=o["numero"])

    def cancelar_os(self, dia: date, o):
        quando = self.agora(dia)
        self.gravar_os(o, "Cancelada", None, quando)
        self.evento("ordem_servico", o["id"], "Cancelada", o["numero"], "Aberta", "Cancelada",
                    {"motivo": "Cliente retirou o equipamento sem o serviço"}, OFICINA, quando)

    def despesas_do_mes(self, dia: date, receita_mes_anterior: float):
        for dia_venc, cat, desc, base, var in DESPESAS_FIXAS:
            venc = dia.replace(day=dia_venc)
            valor = round(base * self.rng.uniform(1 - var, 1 + var), 2)
            mes = venc.strftime("%m/%Y")
            self.conta_pagar(None, None, f"{desc} {mes}", cat, valor, dia, venc, desc)
        if receita_mes_anterior > 0:
            imposto = round(receita_mes_anterior * 0.06, 2)
            self.conta_pagar(None, None, f"DAS Simples Nacional {dia.strftime('%m/%Y')}",
                             "Impostos", imposto, dia, dia.replace(day=20), "DAS")
        if self.rng.random() < 0.35:
            valor = round(self.rng.uniform(150, 600), 2)
            venc = dia.replace(day=self.rng.randint(8, 25))
            self.conta_pagar(None, None, "Manutenção de máquina de costura", "Manutenção", valor,
                             dia, venc, "Manutenção")

    def perda(self, dia: date):
        candidatos = [pid for pid in self.produtos if self.estoque[pid] >= 2]
        if not candidatos:
            return
        pid = self.rng.choice(candidatos)
        self.movimentar(pid, "Saida", "Ajuste_manual", None, 1.0,
                        self.rng.choice(["Avaria no estoque", "Divergência no inventário"]),
                        DONO, self.agora(dia))

    def rodar(self):
        self.preparar_cadastros()
        self.estoque_inicial()
        receita_por_mes = defaultdict(float)
        dia = self.inicio
        while dia <= self.fim:
            if dia.day == 1:
                anterior = (dia - timedelta(days=1)).strftime("%Y-%m")
                self.despesas_do_mes(dia, receita_por_mes.get(anterior, 0.0))
                if self.rng.random() < 0.8:
                    valor = round(self.rng.uniform(25, 70), 2)
                    self.conta_receber(None, None, None, f"Rendimento de aplicação {dia.strftime('%m/%Y')}",
                                       "Rendimentos", valor, dia, dia, 0, 0, DONO, "Rendimento")
            for tarefa, dado in self.agenda.pop(dia, []):
                getattr(self, tarefa)(dia, dado)
            if dia.weekday() == 0:
                self.pedido_compra(dia)
            fator = SAZONALIDADE[dia.month] * DIA_SEMANA[dia.weekday()]
            if fator > 0:
                antes = sum(v[6] for v in self.linhas["vendas"] if v[4] == "Confirmada")
                for _ in range(self._poisson(2.2 * fator)):
                    self.venda(dia)
                depois = sum(v[6] for v in self.linhas["vendas"] if v[4] == "Confirmada")
                receita_por_mes[dia.strftime("%Y-%m")] += depois - antes
                for _ in range(self._poisson(0.55 * fator)):
                    self.abrir_os(dia)
                if self.rng.random() < 0.04:
                    self.perda(dia)
            dia += timedelta(days=1)

    def _poisson(self, lam: float) -> int:
        n, limite, p = 0, pow(2.718281828459045, -lam), 1.0
        while True:
            p *= self.rng.random()
            if p <= limite:
                return n
            n += 1

    COLUNAS = {
        "compras": "id, fornecedor_id, numero, status, data_compra, valor_total, observacoes, usuario_email, created_at, updated_at",
        "compra_itens": "id, compra_id, produto_id, quantidade, preco_unitario, subtotal, created_at",
        "vendas": "id, cliente_id, numero, tipo_venda, status, data_venda, valor_total, observacoes, usuario_email, created_at, updated_at",
        "venda_itens": "id, venda_id, produto_id, quantidade, preco_unitario, subtotal, created_at",
        "ordens_servico": "id, cliente_id, numero, tipo_servico, descricao, status, data_abertura, data_finalizacao, valor_mao_obra, valor_pecas, valor_total, observacoes, usuario_email, created_at, updated_at",
        "ordem_servico_itens": "id, ordem_id, produto_id, quantidade, preco_unitario, subtotal, created_at",
        "estoque_movimentacoes": "id, produto_id, tipo, origem, origem_id, quantidade, saldo_apos, observacao, usuario_email, created_at",
        "contas_pagar": "id, fornecedor_id, compra_id, descricao, categoria, valor, vencimento, status, data_pagamento, usuario_email, created_at, updated_at",
        "contas_receber": "id, cliente_id, venda_id, ordem_id, descricao, categoria, valor, vencimento, status, data_recebimento, usuario_email, created_at, updated_at",
        "historico_eventos": "id, entidade, entidade_id, referencia, acao, status_anterior, status_novo, detalhes, usuario_email, created_at",
    }

    def gravar(self):
        cur = self.cur
        for tabela, colunas in self.COLUNAS.items():
            linhas = self.linhas.get(tabela, [])
            if linhas:
                psycopg2.extras.execute_values(
                    cur, f"INSERT INTO {tabela} ({colunas}) VALUES %s", linhas, page_size=500
                )
        for pid, saldo in self.estoque.items():
            cur.execute(
                "UPDATE produtos SET estoque_atual = %s, preco_custo = %s, updated_at = NOW() WHERE id = %s",
                (saldo, self.custo[pid], pid),
            )


def _database_url(caminho: str) -> str:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    with open(caminho, "rb") as f:
        return tomllib.load(f)["DATABASE_URL"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    modo = ap.add_mutually_exclusive_group(required=True)
    modo.add_argument("--simular", action="store_true", help="gera tudo e desfaz no final")
    modo.add_argument("--confirmar", action="store_true", help="grava no banco (apaga o histórico atual)")
    ap.add_argument("--meses", type=int, default=12)
    ap.add_argument("--semente", type=int, default=42)
    ap.add_argument("--secrets", default=str(Path(".streamlit") / "secrets.toml"))
    args = ap.parse_args()

    fim = date.today()
    inicio = (fim.replace(day=1) - timedelta(days=1)).replace(day=1)
    for _ in range(args.meses - 2):
        inicio = (inicio - timedelta(days=1)).replace(day=1)

    url = _database_url(args.secrets)
    conn = psycopg2.connect(url, connect_timeout=15)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """TRUNCATE historico_eventos, contas_pagar, contas_receber, estoque_movimentacoes,
                   ordem_servico_itens, ordens_servico, venda_itens, vendas, compra_itens, compras"""
            )
            sim = Simulacao(cur, random.Random(args.semente), inicio, fim)
            sim.rodar()
            sim.gravar()
            cur.execute(
                """
                SELECT (SELECT count(*) FROM compras), (SELECT count(*) FROM vendas),
                       (SELECT count(*) FROM ordens_servico), (SELECT count(*) FROM estoque_movimentacoes),
                       (SELECT count(*) FROM contas_pagar), (SELECT count(*) FROM contas_receber),
                       (SELECT count(*) FROM historico_eventos),
                       (SELECT COALESCE(SUM(CASE WHEN tipo='Entrada' THEN valor ELSE -valor END),0) FROM vw_fluxo_caixa),
                       (SELECT count(*) FROM produtos p WHERE estoque_atual <> COALESCE(
                           (SELECT saldo_apos FROM estoque_movimentacoes m WHERE m.produto_id = p.id
                            ORDER BY created_at DESC, saldo_apos LIMIT 1), 0) AND p.ativo)
                """
            )
            r = cur.fetchone()
        print(f"Período: {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}")
        print(f"Compras {r[0]} · Vendas {r[1]} · OS {r[2]} · Movimentações {r[3]}")
        print(f"Contas a pagar {r[4]} · Contas a receber {r[5]} · Eventos {r[6]}")
        print(f"Saldo de caixa: R$ {float(r[7]):,.2f} · Produtos com saldo divergente: {r[8]}")
        if args.confirmar:
            conn.commit()
            print("Gravado.")
        else:
            conn.rollback()
            print("Simulação: nada foi gravado (use --confirmar).")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
