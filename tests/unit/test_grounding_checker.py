"""Unit tests for GroundingChecker (mock LLM)."""

import pytest

from src.graph.state import CitationEntry, RetrievedChunk
from src.services.grounding_checker import GroundingChecker
from tests.conftest import make_chunk


def _make_citation(ref_num: int = 1, chunk_id: str = "doc1.md#c1") -> CitationEntry:
    return CitationEntry(
        ref_num=ref_num,
        chunk_id=chunk_id,
        source_path="docs/doc1.md",
        page=None,
        heading="Section",
        score=0.9,
    )


@pytest.fixture
def mock_llm():
    from tests.conftest import MockLLMClient

    return MockLLMClient()


@pytest.fixture
def mock_registry():
    class Reg:
        def get(self, name: str) -> str:
            return "You are a citation verification assistant. Respond with JSON."

    return Reg()


@pytest.fixture
def checker(mock_llm, mock_registry):
    return GroundingChecker(mock_llm, mock_registry)


def test_grounding_check_passes_when_ratio_below_threshold(checker, mock_llm):
    mock_llm.response = """{
      "claims": [
        {"text": "Employees get 15 days leave", "citation": "[1]", "verdict": "SUPPORTED"}
      ],
      "overall_grounded": true,
      "unsupported_ratio": 0.0
    }"""
    chunks: list[RetrievedChunk] = [make_chunk(text="Employees get 15 days leave.", score=0.9)]
    citations = [_make_citation(1, "doc1.md#c1")]
    passed, notes, ratio = checker.check("Employees get 15 days leave.", chunks, citations)
    assert passed is True
    assert ratio == 0.0
    assert isinstance(notes, list)


def test_grounding_check_fails_when_unsupported_ratio_above_30(checker, mock_llm):
    mock_llm.response = """{
      "claims": [
        {"text": "Claim A", "citation": "[1]", "verdict": "SUPPORTED"},
        {"text": "Claim B", "citation": "[2]", "verdict": "UNSUPPORTED"},
        {"text": "Claim C", "citation": null, "verdict": "UNCITED"}
      ],
      "overall_grounded": false,
      "unsupported_ratio": 0.67
    }"""
    chunks = [
        make_chunk(),
        make_chunk(chunk_id="doc1.md#c2"),
        make_chunk(chunk_id="doc1.md#c3"),
    ]
    citations = [
        _make_citation(1),
        _make_citation(2, "doc1.md#c2"),
        _make_citation(3, "doc1.md#c3"),
    ]
    passed, notes, ratio = checker.check("Claim A. Claim B. Claim C.", chunks, citations)
    assert passed is False
    assert ratio == 0.67
    assert any("Unsupported" in n or "claim" in n.lower() for n in notes)


def test_grounding_check_ratio_exactly_30_passes(checker, mock_llm):
    mock_llm.response = """{"claims": [], "overall_grounded": true, "unsupported_ratio": 0.30}"""
    passed, _, ratio = checker.check("Some answer.", [], [])
    assert passed is True
    assert ratio == 0.30


def test_grounding_check_invalid_json_fails(checker, mock_llm):
    mock_llm.response = "This is not JSON at all."
    passed, notes, ratio = checker.check("Answer", [], [])
    assert passed is False
    assert ratio == 1.0
    assert any("invalid JSON" in n or "JSON" in n for n in notes)


def test_grounding_check_llm_error_fails(checker, mock_llm):
    def raise_err(*args: object, **kwargs: object):  # noqa: ARG001
        raise RuntimeError("API down")

    mock_llm.chat_completion = raise_err
    passed, notes, ratio = checker.check("Answer", [], [])
    assert passed is False
    assert ratio == 1.0
    assert any("LLM" in n or "error" in n.lower() for n in notes)


def test_grounding_check_safety_notes_from_unsupported_claims(checker, mock_llm):
    mock_llm.response = """{
      "claims": [
        {"text": "Exact unsupported claim here", "citation": "[1]", "verdict": "UNSUPPORTED"}
      ],
      "overall_grounded": false,
      "unsupported_ratio": 1.0
    }"""
    chunks = [make_chunk()]
    citations = [_make_citation()]
    passed, notes, _ = checker.check("Exact unsupported claim here", chunks, citations)
    assert passed is False
    assert any("Exact unsupported claim" in n for n in notes)
