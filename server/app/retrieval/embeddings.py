import hashlib
import math
import re

import httpx

from app.core.config import settings


class EmbeddingError(RuntimeError):
    """Raised when an external embedding provider fails unexpectedly."""


def get_embedding_mode() -> str:
    """Return the active embedding backend name."""
    provider = settings.embedding_provider.lower().strip()
    if provider == "huggingface" and settings.hf_api_token:
        return f"huggingface:{settings.hf_embedding_model}"
    if provider in ("openrouter", "openai") and settings.llm_api_key:
        return f"openai_compatible:{settings.embedding_model}"
    if provider == "auto":
        if settings.hf_api_token:
            return f"huggingface:{settings.hf_embedding_model}"
        if settings.llm_api_key:
            return f"openai_compatible:{settings.embedding_model}"
    return "local_hash_384d"


def _local_hash_embedding(text: str, dims: int = 384) -> list[float]:
    """Create a deterministic normalized 384-d unit vector using token & trigram hashing."""
    vec = [0.0] * dims
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    if not tokens:
        vec[0] = 1.0
        return vec

    features = list(tokens)
    for tok in tokens:
        if len(tok) >= 4:
            for i in range(len(tok) - 2):
                features.append(tok[i : i + 3])

    for feat in features:
        digest = hashlib.sha256(feat.encode("utf-8")).digest()
        bucket = int.from_bytes(digest[:4], "big") % dims
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[bucket] += sign

    norm = math.sqrt(sum(val * val for val in vec)) or 1.0
    return [round(val / norm, 6) for val in vec]


async def _embed_via_huggingface(batch: list[str]) -> list[list[float]]:
    """Request embeddings from Hugging Face Inference Router (BAAI/bge-small-en-v1.5)."""
    url = (
        f"https://router.huggingface.co/hf-inference/models/"
        f"{settings.hf_embedding_model}/pipeline/feature-extraction"
    )
    async with httpx.AsyncClient(timeout=45.0) as client:
        response = await client.post(
            url,
            headers={"Authorization": f"Bearer {settings.hf_api_token}"},
            json={"inputs": batch, "options": {"wait_for_model": True}},
        )

    if response.status_code != 200:
        raise EmbeddingError(
            f"Hugging Face Inference API returned {response.status_code}: {response.text[:240]}"
        )

    raw = response.json()
    vectors = []
    for entry in raw:
        if isinstance(entry, list) and entry and isinstance(entry[0], list):
            pooled = [sum(col) / len(entry) for col in zip(*entry)]
            vectors.append(pooled)
        else:
            vectors.append(entry)
    return vectors


async def _embed_via_openai_compatible(batch: list[str]) -> list[list[float]]:
    """Request embeddings from an OpenAI/OpenRouter compatible /embeddings endpoint."""
    url = f"{settings.llm_base_url.rstrip('/')}/embeddings"
    payload = {
        "model": settings.embedding_model,
        "dimensions": settings.embedding_dimensions,
        "input": batch,
    }
    async with httpx.AsyncClient(timeout=45.0) as client:
        response = await client.post(
            url,
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            json=payload,
        )

    if response.status_code != 200:
        raise EmbeddingError(
            f"Embeddings API returned {response.status_code}: {response.text[:240]}"
        )

    items = response.json().get("data", [])
    items.sort(key=lambda item: item.get("index", 0))
    vectors = [item["embedding"] for item in items]
    if len(vectors) != len(batch):
        raise EmbeddingError("Embedding response count mismatch.")
    return vectors


async def _embed_batch(batch: list[str]) -> list[list[float]]:
    """Dispatch a text batch to Hugging Face, OpenAI-compatible API, or local fallback."""
    provider = settings.embedding_provider.lower().strip()

    if provider == "huggingface" and settings.hf_api_token:
        try:
            return await _embed_via_huggingface(batch)
        except EmbeddingError:
            if settings.llm_api_key:
                return await _embed_via_openai_compatible(batch)
            return [_local_hash_embedding(t, settings.embedding_dimensions) for t in batch]

    if provider in ("openrouter", "openai") and settings.llm_api_key:
        return await _embed_via_openai_compatible(batch)

    if provider == "auto":
        if settings.hf_api_token:
            try:
                return await _embed_via_huggingface(batch)
            except EmbeddingError:
                if settings.llm_api_key:
                    return await _embed_via_openai_compatible(batch)
        elif settings.llm_api_key:
            try:
                return await _embed_via_openai_compatible(batch)
            except EmbeddingError:
                pass

    return [_local_hash_embedding(t, settings.embedding_dimensions) for t in batch]


async def embed_texts(texts: list[str], batch_size: int = 24) -> list[list[float]]:
    """Generate embedding vectors for a list of strings in bounded batches."""
    if not texts:
        return []

    all_vectors = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        vectors = await _embed_batch(batch)
        all_vectors.extend(vectors)
    return all_vectors


async def embed_query(text: str) -> list[float]:
    """Generate a single embedding vector for a semantic search query."""
    vectors = await embed_texts([text])
    return vectors[0]
