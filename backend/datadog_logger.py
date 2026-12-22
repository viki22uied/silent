"""Send metrics and alerts to Datadog, or print them when no key is set."""

import logging
import os
import time

log = logging.getLogger("silent_killer")


class DatadogLogger:
    def __init__(self, api_key=None, site=None):
        self.api_key = api_key or os.getenv("DD_API_KEY")
        self.site = site or os.getenv("DD_SITE", "datadoghq.com")
        self.enabled = bool(self.api_key)

    def _client(self):
        from datadog_api_client import ApiClient, Configuration

        config = Configuration(request_timeout=5)
        config.api_key["apiKeyAuth"] = self.api_key
        config.server_variables["site"] = self.site
        return ApiClient(config)

    def send_metrics(self, values, tags=()):
        """Send a few numbers. Returns True only if Datadog accepted them."""
        if not self.enabled:
            return False
        from datadog_api_client.v2.api.metrics_api import MetricsApi
        from datadog_api_client.v2.model.metric_intake_type import MetricIntakeType
        from datadog_api_client.v2.model.metric_payload import MetricPayload
        from datadog_api_client.v2.model.metric_point import MetricPoint
        from datadog_api_client.v2.model.metric_series import MetricSeries

        now = int(time.time())
        series = [
            MetricSeries(metric=f"silent_killer.{name}", type=MetricIntakeType.GAUGE,
                         points=[MetricPoint(timestamp=now, value=float(value))], tags=list(tags))
            for name, value in values.items() if value is not None
        ]
        try:
            with self._client() as client:
                MetricsApi(client).submit_metrics(body=MetricPayload(series=series))
            return True
        except Exception as error:  # monitoring must not break the check itself
            log.warning("Could not send metrics to Datadog: %s", error)
            return False

    def send_alert(self, title, severity, text, tags=()):
        log.warning("ALERT %s (%s): %s", title, severity, text)
        if not self.enabled:
            return False
        from datadog_api_client.v1.api.events_api import EventsApi
        from datadog_api_client.v1.model.event_alert_type import EventAlertType
        from datadog_api_client.v1.model.event_create_request import EventCreateRequest

        kind = EventAlertType.ERROR if severity == "critical" else EventAlertType.WARNING
        try:
            with self._client() as client:
                EventsApi(client).create_event(body=EventCreateRequest(
                    title=title, text=text, alert_type=kind, tags=["service:silent-killer", *tags]))
            return True
        except Exception as error:
            log.warning("Could not send the alert to Datadog: %s", error)
            return False
