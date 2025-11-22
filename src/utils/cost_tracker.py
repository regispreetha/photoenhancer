"""
Cost tracking and budget management for API usage.
Monitors spending, enforces limits, and provides reporting.
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict


@dataclass
class APICall:
    """Record of a single API call."""
    timestamp: str
    service: str  # 'claude_vision', 'replicate', etc.
    cost: float
    tokens_input: int = 0
    tokens_output: int = 0
    metadata: Dict = None

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return asdict(self)


class CostTracker:
    """
    Track API costs and enforce budget limits.
    """

    def __init__(
        self,
        storage_path: Path = Path("./cache/cost_tracking.json"),
        daily_budget: float = 5.0,
        monthly_budget: float = 25.0,
        alert_threshold: float = 0.80
    ):
        """
        Initialize cost tracker.

        Args:
            storage_path: Path to store cost tracking data
            daily_budget: Maximum daily spending in USD
            monthly_budget: Maximum monthly spending in USD
            alert_threshold: Alert when this fraction of budget is used (0.0-1.0)
        """
        self.storage_path = storage_path
        self.daily_budget = daily_budget
        self.monthly_budget = monthly_budget
        self.alert_threshold = alert_threshold

        # Create storage directory
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

        # Load existing data
        self.calls: List[APICall] = []
        self._load_data()

    def _load_data(self) -> None:
        """Load cost tracking data from disk."""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r') as f:
                    data = json.load(f)
                    self.calls = [
                        APICall(**call_data) for call_data in data.get('calls', [])
                    ]
            except Exception as e:
                print(f"Warning: Could not load cost data: {e}")
                self.calls = []

    def _save_data(self) -> None:
        """Save cost tracking data to disk."""
        try:
            data = {
                'calls': [call.to_dict() for call in self.calls],
                'last_updated': datetime.now().isoformat()
            }
            with open(self.storage_path, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Warning: Could not save cost data: {e}")

    def record_api_call(
        self,
        service: str,
        cost: float,
        tokens_input: int = 0,
        tokens_output: int = 0,
        metadata: Optional[Dict] = None
    ) -> None:
        """
        Record a new API call.

        Args:
            service: Service name (e.g., 'claude_vision')
            cost: Cost in USD
            tokens_input: Number of input tokens
            tokens_output: Number of output tokens
            metadata: Optional additional metadata
        """
        call = APICall(
            timestamp=datetime.now().isoformat(),
            service=service,
            cost=cost,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            metadata=metadata or {}
        )

        self.calls.append(call)
        self._save_data()

        # Check for budget alerts
        self._check_budget_alerts()

    def get_total_cost(self, period: str = "all") -> float:
        """
        Get total cost for a specific period.

        Args:
            period: 'day', 'week', 'month', or 'all'

        Returns:
            Total cost in USD
        """
        now = datetime.now()
        filtered_calls = self.calls

        if period == "day":
            cutoff = now - timedelta(days=1)
            filtered_calls = [
                c for c in self.calls
                if datetime.fromisoformat(c.timestamp) > cutoff
            ]
        elif period == "week":
            cutoff = now - timedelta(weeks=1)
            filtered_calls = [
                c for c in self.calls
                if datetime.fromisoformat(c.timestamp) > cutoff
            ]
        elif period == "month":
            cutoff = now - timedelta(days=30)
            filtered_calls = [
                c for c in self.calls
                if datetime.fromisoformat(c.timestamp) > cutoff
            ]

        return sum(call.cost for call in filtered_calls)

    def get_cost_by_service(self, period: str = "all") -> Dict[str, float]:
        """
        Get costs broken down by service.

        Args:
            period: 'day', 'week', 'month', or 'all'

        Returns:
            Dictionary mapping service names to costs
        """
        now = datetime.now()
        costs = defaultdict(float)

        for call in self.calls:
            # Filter by period
            if period == "day":
                cutoff = now - timedelta(days=1)
                if datetime.fromisoformat(call.timestamp) <= cutoff:
                    continue
            elif period == "week":
                cutoff = now - timedelta(weeks=1)
                if datetime.fromisoformat(call.timestamp) <= cutoff:
                    continue
            elif period == "month":
                cutoff = now - timedelta(days=30)
                if datetime.fromisoformat(call.timestamp) <= cutoff:
                    continue

            costs[call.service] += call.cost

        return dict(costs)

    def is_budget_exceeded(self, budget_type: str = "daily") -> bool:
        """
        Check if budget limit has been exceeded.

        Args:
            budget_type: 'daily' or 'monthly'

        Returns:
            True if budget exceeded
        """
        if budget_type == "daily":
            current_cost = self.get_total_cost("day")
            return current_cost >= self.daily_budget
        elif budget_type == "monthly":
            current_cost = self.get_total_cost("month")
            return current_cost >= self.monthly_budget

        return False

    def get_budget_status(self) -> Dict:
        """
        Get current budget status.

        Returns:
            Dictionary with budget information
        """
        daily_cost = self.get_total_cost("day")
        monthly_cost = self.get_total_cost("month")

        return {
            "daily": {
                "spent": daily_cost,
                "budget": self.daily_budget,
                "remaining": max(0, self.daily_budget - daily_cost),
                "percentage": (daily_cost / self.daily_budget * 100) if self.daily_budget > 0 else 0,
                "exceeded": daily_cost >= self.daily_budget
            },
            "monthly": {
                "spent": monthly_cost,
                "budget": self.monthly_budget,
                "remaining": max(0, self.monthly_budget - monthly_cost),
                "percentage": (monthly_cost / self.monthly_budget * 100) if self.monthly_budget > 0 else 0,
                "exceeded": monthly_cost >= self.monthly_budget
            }
        }

    def _check_budget_alerts(self) -> None:
        """Check if budget alerts should be triggered."""
        status = self.get_budget_status()

        # Daily alert
        if status["daily"]["percentage"] >= (self.alert_threshold * 100):
            if not status["daily"]["exceeded"]:
                print(f"\n⚠️  WARNING: Daily budget at {status['daily']['percentage']:.1f}%")
                print(f"   Spent: ${status['daily']['spent']:.2f} of ${self.daily_budget:.2f}")
            else:
                print(f"\n🚫 ALERT: Daily budget exceeded!")
                print(f"   Spent: ${status['daily']['spent']:.2f} (limit: ${self.daily_budget:.2f})")

        # Monthly alert
        if status["monthly"]["percentage"] >= (self.alert_threshold * 100):
            if not status["monthly"]["exceeded"]:
                print(f"\n⚠️  WARNING: Monthly budget at {status['monthly']['percentage']:.1f}%")
                print(f"   Spent: ${status['monthly']['spent']:.2f} of ${self.monthly_budget:.2f}")

    def generate_report(
        self,
        period: str = "month",
        format: str = "text"
    ) -> str:
        """
        Generate a cost report.

        Args:
            period: 'day', 'week', 'month', or 'all'
            format: 'text' or 'csv'

        Returns:
            Formatted report string
        """
        total_cost = self.get_total_cost(period)
        cost_by_service = self.get_cost_by_service(period)
        status = self.get_budget_status()

        if format == "text":
            report = f"\n{'='*60}\n"
            report += f"COST REPORT - {period.upper()}\n"
            report += f"{'='*60}\n\n"

            report += f"Total Cost: ${total_cost:.2f}\n\n"

            report += "Breakdown by Service:\n"
            for service, cost in sorted(cost_by_service.items(), key=lambda x: x[1], reverse=True):
                percentage = (cost / total_cost * 100) if total_cost > 0 else 0
                report += f"  {service:20s}: ${cost:7.2f} ({percentage:5.1f}%)\n"

            report += f"\nBudget Status:\n"
            report += f"  Daily:   ${status['daily']['spent']:.2f} / ${self.daily_budget:.2f} "
            report += f"({status['daily']['percentage']:.1f}%)\n"
            report += f"  Monthly: ${status['monthly']['spent']:.2f} / ${self.monthly_budget:.2f} "
            report += f"({status['monthly']['percentage']:.1f}%)\n"

            report += f"\n{'='*60}\n"
            return report

        elif format == "csv":
            import csv
            from io import StringIO

            output = StringIO()
            writer = csv.writer(output)

            # Header
            writer.writerow(['Service', 'Cost', 'Percentage'])

            # Data rows
            for service, cost in sorted(cost_by_service.items(), key=lambda x: x[1], reverse=True):
                percentage = (cost / total_cost * 100) if total_cost > 0 else 0
                writer.writerow([service, f"{cost:.2f}", f"{percentage:.1f}"])

            # Summary row
            writer.writerow([])
            writer.writerow(['Total', f"{total_cost:.2f}", "100.0"])

            return output.getvalue()

    def reset_tracking(self, period: str = "all") -> None:
        """
        Reset cost tracking data.

        Args:
            period: 'day', 'week', 'month', or 'all'
        """
        if period == "all":
            self.calls = []
        else:
            now = datetime.now()
            if period == "day":
                cutoff = now - timedelta(days=1)
            elif period == "week":
                cutoff = now - timedelta(weeks=1)
            elif period == "month":
                cutoff = now - timedelta(days=30)
            else:
                return

            self.calls = [
                c for c in self.calls
                if datetime.fromisoformat(c.timestamp) <= cutoff
            ]

        self._save_data()

    def estimate_cost(
        self,
        num_images: int,
        use_claude: bool = True,
        avg_tokens_per_image: int = 1500
    ) -> Dict:
        """
        Estimate cost for processing a batch of images.

        Args:
            num_images: Number of images to process
            use_claude: Whether Claude Vision will be used
            avg_tokens_per_image: Average tokens per image analysis

        Returns:
            Cost estimate dictionary
        """
        estimate = {
            "num_images": num_images,
            "local_only_cost": 0.0,
            "hybrid_cost": 0.0,
            "premium_cost": 0.0
        }

        if use_claude:
            # Claude 3.5 Sonnet pricing (approximate)
            # Input: $3/million tokens, Output: $15/million tokens
            # Average image analysis: ~1200 input tokens (image) + 300 input (prompt)
            # + 500 output tokens
            input_tokens = avg_tokens_per_image
            output_tokens = 500

            cost_per_image = (
                (input_tokens / 1_000_000) * 3.00 +
                (output_tokens / 1_000_000) * 15.00
            )

            estimate["hybrid_cost"] = cost_per_image * num_images

        return estimate
