"""Decides a paper's category: rules first, AI only when the rules cannot."""

from server.ai.base import IAIService
from server.domain.category_decision import UNDECIDED, CategoryDecision
from server.domain.enums import CategoryMethod
from server.models import Category
from server.services.category_engine import CategoryEngine
from server.sources.base import FetchedPaper


class PaperClassifier:
    def __init__(self, categories: list[Category], ai: IAIService) -> None:
        self._engine = CategoryEngine(categories)
        self._ids_by_name = {category.name: category.id for category in categories}
        self._ai = ai

    def decide(self, paper: FetchedPaper) -> CategoryDecision:
        decision = self._engine.decide(paper.category_codes, paper.title, paper.abstract)
        if decision.method != CategoryMethod.NONE:
            return decision
        return self.decide_by_ai(paper.title, paper.abstract)

    def decide_by_ai(self, title: str, abstract: str) -> CategoryDecision:
        chosen = self._ai.choose_category(title, abstract, list(self._ids_by_name))
        if chosen not in self._ids_by_name:
            return UNDECIDED
        return CategoryDecision(self._ids_by_name[chosen], CategoryMethod.AI)
