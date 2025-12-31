# Silent Killer - ML Model Degradation Detection

Real-time detection of invisible ML model degradation using confidence-based performance estimation.

## Problem

ML models degrade silently in production. 90% of models lose accuracy over time. 75% have no monitoring. $500M+ annually lost to undetected drift.

## Solution

Silent Killer detects degradation in DAYS using confidence-based performance estimation (no labels needed).

## Features

✓ Data Drift Detection (KS test, PSI, JS distance)
✓ Performance Estimation (confidence-based, no labels!)
✓ Concept Drift Detection (output distribution shift)
✓ Datadog Integration (automatic alerts)

## Quick Start

```
# Install
pip install -r requirements.txt

# Run backend
python backend/app.py

# Backend runs on http://localhost:5000
```

## API

### POST /api/analyze
Analyze model for degradation.

Body:
```
{
  "reference_data": [0.1, 0.2, ...],
  "current_data": [0.15, 0.21, ...],
  "confidence_scores": [0.91, 0.93, ...],
  "predictions": [0, 1, ...],
  "reference_preds": [0, 1, ...]
}
```

## Tech Stack

- Backend: Python, Flask, scikit-learn, scipy
- Frontend: HTML/CSS/JavaScript
- Monitoring: Datadog

## Market

- TAM: $500M+ (every fintech/bank with ML)
- ROI: 50-500x per prevented incident
- Competition: ZERO production solutions

## Team

Built in 48 hours for Datadog Hackathon.

## License

MIT
