from server.domain.enums import CategoryMethod
from server.models import Category
from server.services.category_engine import CategoryEngine, contains_whole_word


def _categories() -> list[Category]:
    return [
        Category(id=1, name="NLP", source_codes=["cs.CL"], keywords=["language model", "RAG"]),
        Category(id=2, name="Vision", source_codes=["cs.CV"], keywords=["image", "segmentation"]),
    ]


def test_primary_source_code_wins() -> None:
    decision = CategoryEngine(_categories()).decide(["cs.CV", "cs.CL"], "A title", "An abstract")
    assert (decision.category_id, decision.method) == (2, CategoryMethod.SOURCE)


def test_keywords_decide_when_no_code_matches() -> None:
    decision = CategoryEngine(_categories()).decide(
        ["cs.XX"], "Better RAG pipelines", "We improve a large language model."
    )
    assert (decision.category_id, decision.method) == (1, CategoryMethod.RULE)


def test_undecided_when_nothing_matches() -> None:
    decision = CategoryEngine(_categories()).decide(["q-bio.NC"], "Neurons", "Spiking cells.")
    assert (decision.category_id, decision.method) == (None, CategoryMethod.NONE)


def test_keyword_match_is_whole_word_and_case_insensitive() -> None:
    assert contains_whole_word("A new rag method", "RAG")
    assert not contains_whole_word("Cloud storage systems", "RAG")
    assert contains_whole_word("text-to-SQL works", "text-to-SQL")
