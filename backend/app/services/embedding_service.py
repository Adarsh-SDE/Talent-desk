from functools import lru_cache

from fastembed import TextEmbedding

from app.core.config import settings


@lru_cache(maxsize=1)
def _model() -> TextEmbedding:
    return TextEmbedding(
        model_name=settings.embed_model,
        cache_dir=str(settings.embed_cache_dir),
    )


def embed(texts: list[str]) -> list[list[float]]:
    """Embed passages with the local fastembed model (no external API call)."""
    return [vector.tolist() for vector in _model().embed(texts)]
