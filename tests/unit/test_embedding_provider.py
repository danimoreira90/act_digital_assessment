"""Unit tests for EmbeddingProvider. Mock SentenceTransformer to avoid loading model."""
from unittest.mock import MagicMock, patch

import pytest

from src.services.embedding_provider import EmbeddingProvider


@patch("src.services.embedding_provider.SentenceTransformer")
def test_embed_texts_returns_list_of_vectors(mock_st: MagicMock) -> None:
    """embed_texts returns list of list[float]."""
    import numpy as np

    mock_st.return_value.encode.return_value = np.array([[0.1] * 384, [0.2] * 384])
    provider = EmbeddingProvider()
    result = provider.embed_texts(["hello", "world"])
    assert len(result) == 2
    assert len(result[0]) == 384
    assert result[0][0] == 0.1
    assert result[1][0] == 0.2


@patch("src.services.embedding_provider.SentenceTransformer")
def test_embed_query_returns_vector(mock_st: MagicMock) -> None:
    """embed_query returns list[float]."""
    import numpy as np

    mock_st.return_value.encode.return_value = np.array([[0.2] * 384])
    provider = EmbeddingProvider()
    result = provider.embed_query("query")
    assert len(result) == 384
    assert result[0] == 0.2


@patch("src.services.embedding_provider.SentenceTransformer")
def test_dimension_property(mock_st: MagicMock) -> None:
    """dimension returns config value."""
    provider = EmbeddingProvider()
    assert provider.dimension == 384


@patch("src.services.embedding_provider.SentenceTransformer")
def test_model_loaded_once(mock_st: MagicMock) -> None:
    """SentenceTransformer is called once in __init__ (P4)."""
    EmbeddingProvider()
    assert mock_st.call_count == 1
