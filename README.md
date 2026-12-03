# Selaria Horizonte — ERP (1ª VA)

ERP simplificado para **loja de selaria e arreios para cavalo**, desenvolvido na disciplina *Sistemas de Informação e Tecnologias* (UFAPE, 2026.2).

Integra cadastro, compras, vendas, estoque, ordens de serviço e financeiro em PostgreSQL (Supabase), com autenticação Google e base preparada para BI na 2ª VA.

**Stack:** Python · Streamlit · PostgreSQL (Supabase) · Auth Google · Streamlit Community Cloud · GitHub

Documentação técnica: [`docs/DOCUMENTACAO_1VA.md`](docs/DOCUMENTACAO_1VA.md)

---

## Módulos

| Módulo | Função |
|---|---|
| Cadastro | Clientes, fornecedores e produtos |
| Compras | Aquisições → entrada de estoque + contas a pagar |
| Vendas | Vendas → saída de estoque + contas a receber |
| Estoque | Saldos, histórico imutável e ajustes manuais |
| Operacional | Ordens de serviço (ajuste/conserto/reforma) |
| Financeiro | Contas a pagar/receber e consolidação |

---

## Pré-requisitos

- Python 3.10+
- Conta no [Supabase](https://supabase.com) (PostgreSQL)
- (Opcional) projeto no [Google Cloud Console](https://console.cloud.google.com/) para Auth Google
- (Opcional) conta no [Streamlit Community Cloud](https://share.streamlit.io) para publicação

---

## 1. Criar o banco no Supabase

1. Crie um projeto em [supabase.com](https://supabase.com) e anote a senha do banco.
2. Em **Project Settings → Database → Connection string → URI**, copie a URL  
   (`postgresql://…@…supabase.com:5432/postgres` ou pooler na porta `6543`).
3. No **SQL Editor**, execute nesta ordem:
   - `sql/schema.sql`
   - `sql/seed.sql`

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

Sem a seção `[auth]` completa, o app abre em **modo desenvolvimento** (usuário simulado `dev@selaria.local`), útil para testar os módulos.

---

## 3. Autenticação Google

1. No [Google Cloud Console](https://console.cloud.google.com/), crie um projeto.
2. **APIs & Services → Credentials → Create OAuth client ID** (tipo *Web application*).
3. Authorized redirect URIs:
   - Local: `http://localhost:8501/oauth2callback`
   - Cloud: `https://SEU-APP.streamlit.app/oauth2callback`
4. Preencha no `secrets.toml` (local) e nos **Secrets** do Streamlit Cloud:

```toml
[auth]
redirect_uri = "https://SEU-APP.streamlit.app/oauth2callback"
cookie_secret = "um-segredo-longo-aleatorio"
client_id = ".....apps.googleusercontent.com"
client_secret = "...."
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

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
3. Em **Advanced settings → Secrets**, cole `DATABASE_URL` e a seção `[auth]` completa.
4. Deploy. A URL será algo como `https://erp-selaria-xxxx.streamlit.app`.

---

## Estrutura

```
erp-selaria/
  app.py              # Entrada / navegação Streamlit
  requirements.txt
  db/                 # Conexão PostgreSQL
  services/           # Regras de negócio integradas
  ui/                 # Interface Streamlit
    paginas/          # Uma tela por módulo (inicio, cadastro, compras...)
    componentes.py    # Cabeçalho, navegação, tabelas, cards
    constantes.py     # Rótulos, status e colunas das listagens
    formatacao.py     # Moeda, quantidade e datas
    estilos.py        # CSS e loader de página
    auth.py           # Login Google
  scripts/            # Keep-alive do Supabase e envio de fotos
  sql/                # schema.sql, seed.sql, reset.sql
    migracoes/        # Alterações incrementais do banco
  docs/               # Documentação 1ª VA
  .streamlit/         # Tema + secrets.toml.example
```

---

## Demonstração sugerida (fluxo completo)

1. **Cadastro** → conferir produtos do seed  
2. **Compras** → nova compra → confirmar → estoque sobe / financeiro gera a pagar  
3. **Vendas** → nova venda → confirmar → estoque desce / financeiro gera a receber  
4. **Operacional** → abrir OS com peças → finalizar → peças consumidas + a receber  
5. **Estoque** → saldos e histórico de movimentações  
6. **Financeiro** → quitar/receber e ver consolidação do mês  
