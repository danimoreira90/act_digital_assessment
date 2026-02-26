"""Template-based refusal message generator. Implements RefusalGeneratorProtocol. No LLM calls."""

from src.services.prompt_registry import PromptRegistry

# Category -> registry template name
CATEGORY_TEMPLATE: dict[str, str] = {
    "politics": "blocked_politics",
    "religion": "blocked_religion",
    "violence": "blocked_violence",
    "drugs": "blocked_drugs",
    "layoffs": "blocked_layoffs",
}
GENERIC_TEMPLATE = "blocked_generic"


class RefusalGenerator:
    """Template-based refusal messages. Deterministic, no LLM, completes in <1ms."""

    def __init__(self, prompt_registry: PromptRegistry) -> None:
        self._registry = prompt_registry

    def generate_refusal(
        self, categories: list[str], query_summary: str | None = None
    ) -> str:
        """Generate refusal from template. Uses first category for specific template; fallback generic."""
        template_name = GENERIC_TEMPLATE
        if categories:
            first = categories[0].lower()
            template_name = CATEGORY_TEMPLATE.get(first, GENERIC_TEMPLATE)
        if template_name == GENERIC_TEMPLATE:
            return self._registry.render(
                GENERIC_TEMPLATE,
                category=categories[0] if categories else "this topic",
                query_summary=query_summary or "",
            )
        return self._registry.get(template_name)
