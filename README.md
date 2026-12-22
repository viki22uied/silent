# Silent Killer - ML Model Degradation Detection

Finds out when a machine learning model is getting worse, even before the true answers (labels) arrive.

Built for the Datadog Hackathon.

## Problem

A model can get worse without any error message. The data changes, the model still answers, and nobody notices until the labels arrive weeks later.

## Features

| Check | How it works |
|---|---|
| **Data drift** | KS test, PSI and Jensen-Shannon distance for every feature. Text columns use a chi-squared test. |
| **Accuracy without labels** | Average Thresholded Confidence: learns a confidence cut-off from labelled data, then estimates accuracy on new data |
| **Output drift** | An Isolation Forest learns the usual output probabilities and counts unusual ones |
| **Datadog** | Sends metrics and alerts when `DD_API_KEY` is set. Without a key, alerts are only printed. |

A feature is marked as drifted only if the change is statistically significant **and** large. This avoids false alarms on big datasets.

## Quick Start

```bash
python -m venv venv
venv\Scripts\activate          # Mac or Linux: source venv/bin/activate
pip install -r requirements.txt
```

There are two apps. On Windows, `START_ALL.bat` starts both.

**1. Dashboard**: check your own scikit-learn model

```bash
python scripts/make_sample.py      # makes a sample model and data
python backend/backend_api.py      # http://localhost:8001
```

Upload `churn_model.joblib`, `old_data.csv` and `new_data_drifted.csv` from the `sample_data` folder. The target column is `Churn`. API docs are at http://localhost:8001/docs.

**2. Demo**: train a model, then compare clean and noisy data

```bash
python backend/app.py              # http://localhost:5003
```

## Results

The demo trains a Random Forest on made-up data. These are averages over 40 batches of 500 rows:

| Batch | Estimated accuracy | Real accuracy | Status |
|---|---|---|---|
| Clean | 95.9% | 97.4% | Healthy, 40 of 40 |
| Noise added | 79.0% | 84.1% | Critical, 40 of 40 |

The estimate sees the drop without labels, but it is not exact. It cannot see mistakes the model is confident about, for example when the meaning of the label changes.

## API

### POST /api/analyze (port 5003)

Check the numbers from any model. Each list needs at least 20 values.

```
{
  "reference_data": [0.1, 0.2, ...],
  "current_data": [0.15, 0.21, ...],
  "confidence_scores": [0.91, 0.93, ...],
  "predictions": [0, 1, ...],
  "reference_preds": [0, 1, ...],
  "baseline_accuracy": 0.92
}
```

`baseline_accuracy` is optional. Without it, only drift is checked. Here the accuracy estimate is the average confidence, so it is only right for a calibrated model.

Other routes: `/api/health`, `/api/initialize`, `/api/test-healthy`, `/api/test-degraded`, `/api/status`, `/api/alerts`.

## Safety

Pickle and joblib files can run code when they are opened. Only upload models you trust. Both apps listen on your own computer only and have no login, so do not put them on the internet as they are.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

## Tech Stack

Python, Flask, FastAPI, scikit-learn, SciPy, pandas, Datadog, HTML and JavaScript.

## License

MIT
