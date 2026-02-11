# Budget Analyzer Agent
from src.embeddings.rag_pipeline import run_rag

class BillReminder:
    def __init__(self):
        pass

    def upcoming_bills(self):
        """
        Ask RAG pipeline to list upcoming bills from all stored documents.
        """
        query = "List all upcoming bills and their due dates."
        answer = run_rag(query)
        return answer


if __name__ == "__main__":
    reminder = BillReminder()
    bills = reminder.upcoming_bills()
    print(bills)
