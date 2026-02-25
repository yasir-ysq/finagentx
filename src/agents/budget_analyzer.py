# Budget Analyzer Agent
from embeddings.rag_pipeline import run_rag
from src.logging_config import get_logger

logger = get_logger(__name__)

class BillReminder:
    def __init__(self):
        pass

    def upcoming_bills(self):
        """
        Ask RAG pipeline to list upcoming bills from all stored documents.
        """
        query = "List all upcoming bills and their due dates."
        logger.info("budget_analysis_requested")
        answer = run_rag(query)
        logger.info("budget_analysis_completed")
        return answer


if __name__ == "__main__":
    reminder = BillReminder()
    bills = reminder.upcoming_bills()
    print(bills)
