# Selaria Horizonte — ERP (1ª VA)

Sistema de gestão (ERP simplificado) para **loja de selaria e arreios para cavalo**, desenvolvido para a disciplina *Sistemas de Informação e Tecnologias* (UFAPE, 2026.2).

**Stack obrigatória:** Python · Streamlit · PostgreSQL (Supabase) · Auth Google · Streamlit Community Cloud · GitHub

---

## Módulos

| Módulo | Função |
|---|---|
| Cadastro | Clientes, fornecedores, produtos |
| Compras | Aquisições → estoque + contas a pagar |
| Vendas | Vendas → estoque + contas a receber |
| Estoque | Saldos, histórico, ajustes |
| Operacional | Ordens de serviço (ajuste/conserto) |
| Financeiro | Contas a pagar/receber e consolidação |

Documentação técnica: [`docs/DOCUMENTACAO_1VA.md`](docs/DOCUMENTACAO_1VA.md)

---

## 1. Criar o banco no Supabase

1. Acesse [https://supabase.com](https://supabase.com) e crie uma conta (pode usar Google).
2. **New project** → anote a senha do banco.
3. Em **Project Settings → Database → Connection string → URI**, copie a URL  
   (formato `postgresql://postgres.[ref]:[SENHA]@aws-0-....pooler.supabase.com:6543/postgres`  
   ou a connection string direta na porta `5432`).
4. Abra **SQL Editor** e execute, nesta ordem:
   - conteúdo de `sql/schema.sql`
   - conteúdo de `sql/seed.sql`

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

Sem a seção `[auth]` completa, o sistema abre em **modo desenvolvimento** (login simulado), útil para testar módulos.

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

Documentação: [Streamlit Authentication](https://docs.streamlit.io/develop/concepts/connections/authentication)

---

## 4. GitHub

```powershell
cd "$env:USERPROFILE\OneDrive\Documentos\erp-selaria"
git init
git add .
git commit -m "Initial commit: ERP Selaria Horizonte (1a VA)"
gh repo create erp-selaria --private --source=. --remote=origin --push
```

(Ou crie o repositório pela interface do GitHub e faça `git remote add` + `git push`.)

> Nunca versionar `.streamlit/secrets.toml` (já está no `.gitignore`).

---

## 5. Publicar no Streamlit Community Cloud

1. Acesse [https://share.streamlit.io](https://share.streamlit.io) e entre com GitHub.
2. **New app** → selecione o repositório `erp-selaria`, branch `main`, arquivo `app.py`.
3. Em **Advanced settings → Secrets**, cole `DATABASE_URL` e a seção `[auth]` completa.
4. Deploy. A URL pública será algo como `https://erp-selaria-xxxx.streamlit.app`.

---

## Estrutura

```
erp-selaria/
  app.py
  requirements.txt
  db/           # conexão PostgreSQL
  services/     # regras de negócio integradas
  modules/      # telas Streamlit
  sql/          # schema + seed
  docs/         # documentação 1ª VA
  .streamlit/   # tema + exemplo de secrets
```

---

## Demonstração sugerida (fluxo completo)

1. Cadastro → conferir produtos do seed  
2. Compras → nova compra → confirmar → Estoque sobe / Financeiro gera a pagar  
3. Vendas → nova venda → confirmar → Estoque desce / Financeiro gera a receber  
4. Operacional → abrir OS com peças → finalizar → peças consumidas + a receber  
5. Financeiro → quitar/receber e ver consolidação do mês  
