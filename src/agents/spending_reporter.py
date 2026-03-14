# Spending Reporter Agent
from embeddings.rag_pipeline import run_rag
from logging_config import get_logger

logger = get_logger(__name__)


class SpendingReporter:
    def __init__(self):
        pass

    def generate_report(self, month: str):
        """
        Generate a detailed spending report for the given month
        including categories, totals, and insights.
        """
        query = (
            f"Generate a detailed spending report for {month} "
            "with totals, categories, and any notable trends."
        )
        answer = run_rag(query)
        return answer


if __name__ == "__main__":
    reporter = SpendingReporter()
    report = reporter.generate_report("January 2026")
    print(report)
