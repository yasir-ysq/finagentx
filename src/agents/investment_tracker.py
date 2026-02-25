# Investment Tracker Agent
from embeddings.rag_pipeline import run_rag
from src.logging_config import get_logger

logger = get_logger(__name__)

class InvestmentTracker:
    def __init__(self):
        pass

    def portfolio_summary(self):
        """
        Summarize all investment-related documents,
        including gains, losses, and portfolio status.
        """
        query = "Summarize my current investment portfolio, including gains, losses, and overall status."
        logger.info("portfolio_summary_requested")
        answer = run_rag(query)
        logger.info("portfolio_summary_completed")
        return answer

    def investment_performance(self, period: str):
        """
        Generate a performance report for a given period.
        """
        query = f"Provide an investment performance summary for {period}, including returns and changes."
        logger.info("investment_performance_requested", period=period)
        answer = run_rag(query)
        logger.info("investment_performance_completed", period=period)
        return answer


if __name__ == "__main__":
    tracker = InvestmentTracker()
    summary = tracker.portfolio_summary()
    print(summary)
    performance = tracker.investment_performance("2025 Q4")
    print(performance)
