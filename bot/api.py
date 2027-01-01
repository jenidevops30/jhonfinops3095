import hmac
import logging
import os
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from main import AdvancedFinOpsOrchestrator

app = Flask(__name__)
logger = logging.getLogger(__name__)

# The Python API is an internal service. Configure the same token on the
# Node.js backend and Python service; never commit the token to source control.
@app.before_request
def require_service_token():
    if request.endpoint == "health":
        return None

    expected = os.getenv("FINOPS_SERVICE_TOKEN", "")
    supplied = request.headers.get("Authorization", "")
    supplied = supplied[7:] if supplied.startswith("Bearer ") else ""

    if not expected:
        return jsonify({"success": False, "message": "Service authentication is not configured"}), 503
    if not supplied or not hmac.compare_digest(supplied, expected):
        return jsonify({"success": False, "message": "Unauthorized"}), 401
    return None


# Always start the API orchestrator in dry-run mode. Live execution is not
# exposed through HTTP endpoints.
orchestrator = AdvancedFinOpsOrchestrator(region="us-east-1", dry_run=True)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "finops-bot",
        "time": datetime.now(timezone.utc).isoformat()
    })


@app.route("/dashboard", methods=["GET"])
def dashboard():
    """Return measured discovery and recommendation counts only.

    Actual spend is intentionally unavailable until a real Cost Explorer
    collection path is wired into this endpoint. Potential savings are not
    reported as realised savings or total cost.
    """
    try:
        discovery = orchestrator.run_discovery()
        optimization = orchestrator.run_optimization_analysis()
        anomaly_results = orchestrator.run_anomaly_detection()
        budget_results = orchestrator.run_budget_management()

        anomalies = anomaly_results.get("anomalies_detected", [])
        if not isinstance(anomalies, list):
            anomalies = []

        budget_summary = budget_results.get("budget_summary", {})
        potential_savings = optimization.get("potential_monthly_savings")

        return jsonify({
            "success": True,
            "source": "python-finops-bot",
            "data": {
                "totalCost": None,
                "monthlySavings": None,
                "potentialMonthlySavings": potential_savings,
                "optimizationOpportunities": optimization.get("optimizations_found"),
                "activeAnomalies": len(anomalies),
                "resourceCount": discovery.get("resources_discovered"),
                "budgetUtilization": budget_summary.get("average_utilization"),
                "dataStatus": "partial",
                "unavailableMetrics": ["totalCost", "realisedMonthlySavings"],
                "lastUpdated": datetime.now(timezone.utc).isoformat()
            }
        })
    except Exception:
        logger.exception("Dashboard data collection failed")
        return jsonify({
            "success": False,
            "source": "python-finops-bot",
            "message": "Dashboard data collection failed",
            "data": {}
        }), 500


@app.route("/metrics", methods=["GET"])
def metrics():
    """Expose unavailable KPIs as null rather than fabricated measurements."""
    try:
        optimization = orchestrator.run_optimization_analysis()
        return jsonify({
            "source": "python-finops-bot",
            "data": {
                "costTrend": None,
                "savingsRate": None,
                "efficiencyScore": None,
                "optimizationRate": None,
                "anomalyDetectionRate": None,
                "optimizationOpportunities": optimization.get("optimizations_found"),
                "potentialMonthlySavings": optimization.get("potential_monthly_savings"),
                "dataStatus": "partial",
                "unavailableMetrics": [
                    "costTrend",
                    "savingsRate",
                    "efficiencyScore",
                    "optimizationRate",
                    "anomalyDetectionRate"
                ]
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
    except Exception:
        logger.exception("Metrics generation failed")
        return jsonify({
            "source": "python-finops-bot",
            "error": "Metrics generation failed",
            "data": {}
        }), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=7000)
