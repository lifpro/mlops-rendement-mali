"""Génère monitoring/grafana/dashboards/api_rendement.json (dashboard-as-code)."""
import json
from pathlib import Path

DS = {"type": "prometheus", "uid": "prometheus"}


def panel(pid, title, expr, x, y, unit="short", kind="timeseries", legend="{{endpoint}}"):
    return {
        "id": pid, "type": kind, "title": title, "datasource": DS,
        "gridPos": {"h": 8, "w": 12, "x": x, "y": y},
        "fieldConfig": {"defaults": {"unit": unit}, "overrides": []},
        "targets": [{"refId": "A", "datasource": DS, "expr": expr, "legendFormat": legend}],
    }


dashboard = {
    "uid": "api-rendement", "title": "API Rendement Mali – supervision",
    "schemaVersion": 39, "version": 1, "refresh": "10s", "time": {"from": "now-1h", "to": "now"},
    "tags": ["mlops", "rendement"],
    "panels": [
        panel(1, "Débit (requêtes/s)", "sum by (endpoint) (rate(api_requests_total[1m]))", 0, 0, "reqps"),
        panel(2, "Latence p95 (s)",
              "histogram_quantile(0.95, sum by (le, endpoint) (rate(api_request_latency_seconds_bucket[5m])))",
              12, 0, "s"),
        panel(3, "Taux d'erreurs 5xx",
              'sum(rate(api_requests_total{status=~"5.."}[5m])) / sum(rate(api_requests_total[5m]))',
              0, 8, "percentunit", legend="erreurs"),
        panel(4, "Prédictions par niveau de risque (par minute)",
              "sum by (niveau_risque) (rate(rendement_predictions_total[5m])) * 60", 12, 8,
              legend="{{niveau_risque}}"),
        panel(5, "Distribution des probabilités prédites",
              "sum by (le) (increase(rendement_probabilite_faible_bucket[15m]))", 0, 16,
              kind="bargauge", legend="{{le}}"),
    ],
}

out = Path(__file__).resolve().parents[1] / "monitoring/grafana/dashboards/api_rendement.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(dashboard, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Dashboard écrit : {out}")
