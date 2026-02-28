"""Property-based tests using Hypothesis."""

from hypothesis import given, settings
from hypothesis import strategies as st

from src.services.normalizer import Normalizer


@given(
    st.text(
        min_size=1,
        max_size=200,
        alphabet=st.characters(whitelist_categories=("L", "N", "Z")),
    )
)
@settings(max_examples=50, deadline=5000)
def test_normalize_idempotent(text: str) -> None:
    """normalize(normalize(x)) == normalize(x)."""
    normalizer = Normalizer()
    once, _ = normalizer.normalize(text)
    twice, _ = normalizer.normalize(once)
    assert once == twice


@given(st.text(min_size=0, max_size=500))
@settings(max_examples=50, deadline=5000)
def test_normalize_never_crashes(text: str) -> None:
    """Normalizer should never raise on any input."""
    normalizer = Normalizer()
    result, lang = normalizer.normalize(text)
    assert isinstance(result, str)
    assert isinstance(lang, str)
