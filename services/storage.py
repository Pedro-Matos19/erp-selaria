from __future__ import annotations

import io
import logging
import os
import uuid
from urllib.parse import quote

import requests
from PIL import Image, ImageOps, UnidentifiedImageError

log = logging.getLogger(__name__)

BUCKET = "product_imgs"
LADO_MAXIMO = 1200
QUALIDADE = 82


def _config(nome: str) -> str:
    try:
        import streamlit as st

        valor = st.secrets.get(nome)
        if valor:
            return str(valor)
    except Exception:
        pass
    return os.environ.get(nome, "")


def _base_url() -> str:
    url = _config("SUPABASE_URL").rstrip("/")
    if not url:
        raise RuntimeError("SUPABASE_URL não configurada.")
    return url


def _headers(chave: str) -> dict[str, str]:
    return {"apikey": chave, "Authorization": f"Bearer {chave}"}


def upload_habilitado() -> bool:
    return bool(_config("SUPABASE_URL") and _config("SUPABASE_SERVICE_KEY"))


def url_publica(caminho: str | None) -> str | None:
    if not caminho:
        return None
    url = _config("SUPABASE_URL").rstrip("/")
    if not url:
        return None
    return f"{url}/storage/v1/object/public/{BUCKET}/{quote(str(caminho))}"


def preparar_imagem(dados: bytes) -> bytes:
    try:
        imagem = ImageOps.exif_transpose(Image.open(io.BytesIO(dados)))
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError) as e:
        raise ValueError("O arquivo não é uma imagem válida (use JPG, PNG ou WEBP).") from e
    tem_alpha = imagem.mode in ("RGBA", "LA") or (
        imagem.mode == "P" and "transparency" in imagem.info
    )
    imagem = imagem.convert("RGBA" if tem_alpha else "RGB")
    imagem.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
    saida = io.BytesIO()
    imagem.save(saida, "WEBP", quality=QUALIDADE, method=6)
    return saida.getvalue()


def enviar(caminho: str, dados: bytes, chave: str | None = None, base_url: str | None = None) -> str:
    chave = chave or _config("SUPABASE_SERVICE_KEY")
    if not chave:
        raise RuntimeError("SUPABASE_SERVICE_KEY não configurada.")
    base = (base_url or _base_url()).rstrip("/")
    try:
        resp = _post_foto(base, caminho, chave, dados)
    except requests.RequestException as e:
        log.warning("Falha de rede ao enviar foto %s: %s", caminho, e)
        raise RuntimeError("Sem conexão com o armazenamento de fotos. Tente de novo.") from e
    if not resp.ok:
        log.warning("Upload de foto %s recusado (%s): %s", caminho, resp.status_code, resp.text[:500])
        raise RuntimeError(f"O armazenamento recusou a foto (código {resp.status_code}).")
    return caminho


def _post_foto(base: str, caminho: str, chave: str, dados: bytes) -> requests.Response:
    return requests.post(
        f"{base}/storage/v1/object/{BUCKET}/{quote(caminho)}",
        headers={
            **_headers(chave),
            "Content-Type": "image/webp",
            "x-upsert": "true",
            "cache-control": "3600",
        },
        data=dados,
        timeout=60,
    )


def remover(caminho: str | None) -> None:
    if not caminho or not upload_habilitado():
        return
    try:
        resp = requests.delete(
            f"{_base_url()}/storage/v1/object/{BUCKET}",
            headers={**_headers(_config("SUPABASE_SERVICE_KEY")), "Content-Type": "application/json"},
            json={"prefixes": [caminho]},
            timeout=30,
        )
    except requests.RequestException as e:
        log.warning("Falha de rede ao remover foto %s: %s", caminho, e)
        raise RuntimeError("Sem conexão com o armazenamento de fotos. Tente de novo.") from e
    if not resp.ok:
        log.warning("Remoção da foto %s recusada (%s): %s", caminho, resp.status_code, resp.text[:500])
        raise RuntimeError(f"O armazenamento recusou remover a foto (código {resp.status_code}).")


def salvar_foto_produto(produto_id: str, dados: bytes, caminho_anterior: str | None = None) -> str:
    caminho = f"{produto_id}/{uuid.uuid4().hex}.webp"
    enviar(caminho, preparar_imagem(dados))
    if caminho_anterior and caminho_anterior != caminho:
        try:
            remover(caminho_anterior)
        except Exception:
            # A foto nova já está salva; a antiga fica órfã no bucket, só registra.
            log.warning("Foto antiga %s não foi removida", caminho_anterior, exc_info=True)
    return caminho
