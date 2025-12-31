import os
import json
from datetime import datetime

class DatadogLogger:
    """Log to Datadog (mock for demo)"""
    
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv('DATADOG_API_KEY')
        self.use_mock = not self.api_key
        self.logs = []
    
    def send_alert(self, title, severity, details):
        """Send alert"""
        log = {
            'timestamp': datetime.utcnow().isoformat(),
            'service': 'silent-killer',
            'title': title,
            'severity': severity,
            'details': details,
            'tags': ['ml-monitoring', 'drift-detection']
        }
        
        self.logs.append(log)
        
        if self.use_mock:
            print(f"[DATADOG ALERT] {title} ({severity})")
        else:
            # Real Datadog integration here
            pass
        
        return log
    
    def get_logs(self):
        """Get all logs"""
        return self.logs
