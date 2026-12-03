from __future__ import annotations

import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from services.storage import enviar, preparar_imagem

FOTOS = {
    "espora-intermediaria": "esp inter.jpg",
    "espora-profissional": "espora pro.png",
    "kit-sela-semiprofissional": "kit inter sem fundo.png",
    "selas-intermediarias": "sela inter.jpeg",
    "selas-de-campo": "sela de campo.jpeg",
    "selas-premium": "sela natural premium.jpeg",
    "sela-profissional": "sela pro 2.jpeg",
    "kit-sela-profissional": "kit pro 9.png",
    "kit-sela-de-campo": "kit campo sem fundo.png",
    "conjunto-de-la": "Conjunto lã.jpg",
    "conjunto-neoprene": "conjunto neoprene.jpg",
    "forro-oval": "forro indiano oval1.jpg",
    "cortadeira": "cortadeira.jpg",
    "queixeira": "queixeira de couro.jpeg",
    "bridao": "bridão 1.jpg",
    "breque-professora": "breque 1.jpg",
    "bridia": "bridia 1.jpg",
    "luva-padrao": "luva 5.jpg",
    "cabecada": "orelha com fivela americada 3.jpg",
}


def config(nome: str) -> str:
    valor = os.environ.get(nome)
    if not valor:
        secrets = RAIZ / ".streamlit" / "secrets.toml"
        if secrets.exists():
            import tomllib

            valor = tomllib.loads(secrets.read_text(encoding="utf-8")).get(nome)
    if not valor:
        sys.exit(f"{nome} não configurada (variável de ambiente ou .streamlit/secrets.toml).")
    return str(valor)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Uso: python scripts/enviar_fotos_seed.py <pasta-com-as-fotos>")
    pasta = Path(sys.argv[1])
    base_url = config("SUPABASE_URL")
    chave = config("SUPABASE_SERVICE_KEY")

    faltando = [f for f in FOTOS.values() if not (pasta / f).exists()]
    if faltando:
        sys.exit("Arquivos não encontrados: " + ", ".join(faltando))

    for slug, arquivo in FOTOS.items():
        dados = preparar_imagem((pasta / arquivo).read_bytes())
        enviar(f"seed/{slug}.webp", dados, chave=chave, base_url=base_url)
        print(f"ok  seed/{slug}.webp  ({len(dados) // 1024} KB)  <- {arquivo}")


if __name__ == "__main__":
    main()
