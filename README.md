# Selaria Horizonte — ERP (1ª VA)

ERP simplificado para **loja de selaria e arreios para cavalo**, desenvolvido na disciplina *Sistemas de Informação e Tecnologias* (UFAPE, 2026.2).

Integra cadastro, compras, vendas, estoque, ordens de serviço e financeiro em PostgreSQL (Supabase), com autenticação Google e base preparada para BI na 2ª VA.

**Stack:** Python · Streamlit · PostgreSQL (Supabase) · Auth Google · Streamlit Community Cloud · GitHub

**App publicado:** https://erp-selaria.streamlit.app

Documentação técnica: [`docs/DOCUMENTACAO_1VA.md`](docs/DOCUMENTACAO_1VA.md)

---

## Módulos

| Módulo | Função |
|---|---|
| Cadastro | Clientes, fornecedores e produtos (localização no estoque e foto no Supabase Storage) |
| Compras | Pedido → confirmação na chegada → entrada de estoque + conta a pagar |
| Vendas | Orçamento → venda → saída de estoque + conta a receber + comprovante |
| Estoque | Saldos, mínimo, histórico imutável e ajustes com motivo |
| Operacional | Ordens de serviço (ajuste/conserto/reforma) + comprovante |
| Financeiro | Contas por categoria, despesas/receitas avulsas, baixa com data e fluxo de caixa |

Toda mudança de estado fica registrada em `historico_eventos` (quem, quando, de/para).

---

## Pré-requisitos

- Python 3.10+
- Conta no [Supabase](https://supabase.com) (PostgreSQL)
- (Opcional) projeto no [Google Cloud Console](https://console.cloud.google.com/) para Auth Google
- (Opcional) conta no [Streamlit Community Cloud](https://share.streamlit.io) para publicação

---

## 1. Criar o banco no Supabase

1. Crie um projeto em [supabase.com](https://supabase.com) e anote a senha do banco.
2. Em **Project Settings → Database → Connection string**, copie a URI.
   - Na sua máquina: conexão direta, `postgresql://…@db.<ref>.supabase.co:5432/postgres`.
   - No Streamlit Cloud: **Session pooler**, `postgresql://…@….pooler.supabase.com:5432/postgres`.
3. No **SQL Editor**, execute nesta ordem:
   - `sql/schema.sql` (estrutura completa, inclusive RLS)
   - `sql/seed.sql` (clientes, fornecedores e produtos)
4. Gere o histórico de 12 meses (compras, vendas, OS, financeiro) para a análise da 2ª VA:

```powershell
python scripts/gerar_historico.py --simular     # só mostra o resumo
python scripts/gerar_historico.py --confirmar   # grava (apaga o histórico operacional anterior)
```

Bancos criados antes desta versão: aplique as migrações de `sql/migracoes/` em ordem.

---

## 2. Rodar localmente

```powershell
cd "$env:USERPROFILE\OneDrive\Documentos\erp-selaria"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml
```

Edite `.streamlit/secrets.toml` e preencha `DATABASE_URL` com a URI do Supabase.

```powershell
streamlit run app.py
```

Para testar localmente sem login Google, adicione `MODO_DESENVOLVIMENTO = true` ao `secrets.toml` local. Sem `[auth]` e sem essa chave, o app **não abre** (falha fechada). Nunca ligue esse modo no Streamlit Cloud.

---

## 3. Autenticação Google

1. No [Google Cloud Console](https://console.cloud.google.com/), crie um projeto.
2. **APIs & Services → Credentials → Create OAuth client ID** (tipo *Web application*).
3. Authorized redirect URIs:
   - Local: `http://localhost:8501/oauth2callback`
   - Cloud: `https://erp-selaria.streamlit.app/oauth2callback`
4. Preencha no `secrets.toml` (local) e nos **Secrets** do Streamlit Cloud:

```toml
[acesso]
emails = ["seu-email@gmail.com"]

[auth]
redirect_uri = "https://erp-selaria.streamlit.app/oauth2callback"
cookie_secret = "um-segredo-longo-aleatorio"
client_id = ".....apps.googleusercontent.com"
client_secret = "...."
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

Só entram as contas listadas em `[acesso].emails` (e-mails ou domínios começando com `@`). Usuários desativados na tabela `usuarios` (`ativo = false`) são bloqueados.

Gere o `cookie_secret` com `python -c "import secrets; print(secrets.token_hex(32))"`.

Referência: [Streamlit Authentication](https://docs.streamlit.io/develop/concepts/connections/authentication)

---

## 4. GitHub

O repositório já pode existir. Para publicar ou atualizar:

```powershell
git add .
git commit -m "docs: atualiza README e documentacao 1a VA"
git push -u origin main
```

> Nunca versionar `.streamlit/secrets.toml` (já está no `.gitignore`).

---

## 5. Publicar no Streamlit Community Cloud

1. Acesse [share.streamlit.io](https://share.streamlit.io) e entre com GitHub.
2. **New app** → repositório `erp-selaria`, branch `main`, arquivo `app.py`.
3. Em **Advanced settings → Python version**, escolha 3.12.
4. Em **Advanced settings → Secrets**, cole `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `[acesso]` e `[auth]`.
   - Use a connection string **Session pooler** do Supabase (`…pooler.supabase.com:5432`). A conexão direta `db.<ref>.supabase.co` é só IPv6 e não funciona no Streamlit Cloud.
   - Em `[auth]`, `redirect_uri` deve ser `https://erp-selaria.streamlit.app/oauth2callback`, e essa mesma URL precisa estar cadastrada no Google Cloud.
5. O app publicado está em https://erp-selaria.streamlit.app.

---

## Estrutura

```
erp-selaria/
  app.py              # Entrada / navegação Streamlit
  requirements.txt
  db/                 # Conexão PostgreSQL
  services/           # Regras de negócio integradas (+ auditoria e comprovantes)
  ui/                 # Interface Streamlit
    paginas/          # Uma tela por módulo (inicio, cadastro, compras...)
    componentes.py    # Cabeçalho, navegação, tabelas, cards
    constantes.py     # Rótulos, status e colunas das listagens
    formatacao.py     # Moeda, quantidade e datas
    estilos.py        # CSS e loader de página
    auth.py           # Login Google
  scripts/            # Gerador de histórico, keep-alive do Supabase, envio de fotos
  sql/                # schema.sql, seed.sql, reset.sql
    migracoes/        # Alterações incrementais do banco
  docs/               # Documentação 1ª VA
  .streamlit/         # Tema + secrets.toml.example
```

---

## Demonstração sugerida (fluxo completo)

1. **Cadastro** → cadastrar cliente e produto (com localização)  
2. **Compras** → nova compra → confirmar → estoque sobe / financeiro gera a pagar  
3. **Vendas** → novo orçamento → confirmar → estoque desce / a receber / baixar comprovante  
4. **Operacional** → abrir OS com peças → iniciar → finalizar → peças consumidas + a receber  
5. **Estoque** → saldos, abaixo do mínimo e histórico de movimentações  
6. **Financeiro** → registrar recebimento, lançar despesa avulsa e ver o fluxo de caixa  
7. Em qualquer documento → **Histórico do documento** mostra quem fez o quê e quando  
