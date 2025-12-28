"""Embedding generation for semantic search.

Supports OpenRouter (multiple models) or direct OpenAI API.
Uses text-embedding-3-small (1536 dimensions) by default for cost-effective embeddings.
"""

from typing import List
from openai import OpenAI
from src.config import config


def generate_embedding(text: str) -> List[float]:
    """Generate embedding for a single text.

    Args:
        text: Text to embed (insight or query)

    Returns:
        1536-dimensional embedding vector
    """
    if config.use_openrouter():
        return _generate_embedding_openrouter(text)
    else:
        return _generate_embedding_openai(text)


def generate_embeddings_batch(texts: List[str]) -> List[List[float]]:
    """Generate embeddings for multiple texts (batch processing).

    Args:
        texts: List of texts to embed

    Returns:
        List of 1536-dimensional embedding vectors

    Notes:
        - Batch processing is more efficient than individual calls
        - Returns embeddings in same order as input
    """
    if not texts:
        return []

    if config.use_openrouter():
        return _generate_embeddings_batch_openrouter(texts)
    else:
        return _generate_embeddings_batch_openai(texts)


def _generate_embedding_openrouter(text: str) -> List[float]:
    """Generate embedding using OpenRouter API.

    Args:
        text: Text to embed

    Returns:
        Embedding vector
    """
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=config.OPENROUTER_API_KEY
    )

    response = client.embeddings.create(
        model=config.EMBEDDING_MODEL,
        input=text,
        encoding_format="float"
    )

    return response.data[0].embedding


def _generate_embeddings_batch_openrouter(texts: List[str]) -> List[List[float]]:
    """Generate embeddings in batch using OpenRouter API.

    Args:
        texts: List of texts to embed

    Returns:
        List of embedding vectors
    """
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=config.OPENROUTER_API_KEY
    )

    response = client.embeddings.create(
        model=config.EMBEDDING_MODEL,
        input=texts,
        encoding_format="float"
    )

    return [item.embedding for item in response.data]


def _generate_embedding_openai(text: str) -> List[float]:
    """Generate embedding using direct OpenAI API.

    Args:
        text: Text to embed

    Returns:
        Embedding vector
    """
    client = OpenAI(api_key=config.OPENAI_API_KEY)

    response = client.embeddings.create(
        model=config.EMBEDDING_MODEL,
        input=text,
        encoding_format="float"
    )

    return response.data[0].embedding


def _generate_embeddings_batch_openai(texts: List[str]) -> List[List[float]]:
    """Generate embeddings in batch using direct OpenAI API.

    Args:
        texts: List of texts to embed

    Returns:
        List of embedding vectors
    """
    client = OpenAI(api_key=config.OPENAI_API_KEY)

    response = client.embeddings.create(
        model=config.EMBEDDING_MODEL,
        input=texts,
        encoding_format="float"
    )

    return [item.embedding for item in response.data]
