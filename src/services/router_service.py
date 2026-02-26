"""Rule-based router. No LLM calls, <50ms. Implements RouterProtocol."""
import re

from src.graph.state import ComplianceResult, RouteDecision


# RAG: "our" + one of these (anywhere in query)
RAG_OUR_PAIRS = ["policy", "handbook", "guide", "benefits", "procedure"]
# RAG: any of these (contiguous)
RAG_ANY = ["company", "handbook", "employee handbook", "internal", "document"]
# RAG: phrases
RAG_PHRASES = ["according to", "what does the"]
SPECIALIST_SUMMARIZER = "summarize"
SPECIALIST_POLICY_EXPLAINER = re.compile(r"explain\s+.*\s+policy", re.IGNORECASE)


class RouterService:
    """Rule-based routing. Raises ValueError if compliance is BLOCKED."""

    def route(
        self,
        query_normalized: str,
        compliance: ComplianceResult,
        available_specialists: list[str],
    ) -> RouteDecision:
        """Determine response mode. Raises ValueError if compliance is BLOCKED."""
        if compliance.get("decision") == "BLOCKED":
            raise ValueError("Router must not be called with BLOCKED compliance")
        q = (query_normalized or "").lower()
        # RAG: "our" + any of policy/handbook/guide/benefits/procedure (individual words)
        if "our" in q:
            for w in RAG_OUR_PAIRS:
                if w in q:
                    return {
                        "mode": "RAG",
                        "reason": f"query signals RAG: our + {w!r}",
                        "specialist_name": None,
                    }
        # RAG: any of these phrases/words
        for sig in RAG_ANY:
            if sig in q:
                return {
                    "mode": "RAG",
                    "reason": f"query signals RAG: {sig!r}",
                    "specialist_name": None,
                }
        # RAG: phrases
        for phrase in RAG_PHRASES:
            if phrase in q:
                return {
                    "mode": "RAG",
                    "reason": f"query signals RAG: {phrase!r}",
                    "specialist_name": None,
                }
        # SPECIALIST: summarize → Summarizer
        if SPECIALIST_SUMMARIZER in q and "Summarizer" in available_specialists:
            return {
                "mode": "SPECIALIST",
                "reason": "query asks to summarize",
                "specialist_name": "Summarizer",
            }
        # SPECIALIST: explain ... policy → PolicyExplainer
        if SPECIALIST_POLICY_EXPLAINER.search(q) and "PolicyExplainer" in available_specialists:
            return {
                "mode": "SPECIALIST",
                "reason": "query asks to explain policy",
                "specialist_name": "PolicyExplainer",
            }
        # Default
        return {
            "mode": "DIRECT",
            "reason": "default direct",
            "specialist_name": None,
        }
