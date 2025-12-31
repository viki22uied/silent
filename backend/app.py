from flask import Flask, jsonify, request
from flask_cors import CORS
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from silent_killer import SilentKiller
from datetime import datetime

app = Flask(__name__)
CORS(app)

try:
    killer = SilentKiller()
    print("[INIT] SilentKiller loaded successfully")
except Exception as e:
    print(f"[ERROR] Failed to initialize SilentKiller: {e}")
    import traceback
    traceback.print_exc()
    killer = None

model_initialized = False

@app.route('/api/health', methods=['GET'])
def health():
    if killer is None:
        return jsonify({'status': 'error', 'message': 'Backend initialization failed', 'timestamp': datetime.utcnow().isoformat()}), 500
    return jsonify({'status': 'healthy', 'timestamp': datetime.utcnow().isoformat(), 'model_initialized': model_initialized})

@app.route('/api/initialize', methods=['POST'])
def initialize():
    global model_initialized
    try:
        print("\n" + "="*60)
        print("INITIALIZING SILENT KILLER")
        print("="*60)
        baseline_accuracy = killer.initialize_model()
        model_initialized = True
        return jsonify({'success': True, 'message': 'Model trained successfully', 'baseline_accuracy': baseline_accuracy, 'timestamp': datetime.utcnow().isoformat()})
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 400

@app.route('/api/test-healthy', methods=['POST'])
def test_healthy():
    try:
        if not model_initialized:
            return jsonify({'error': 'Model not initialized. Call /api/initialize first'}), 400
        print("\n" + "="*60)
        print("TESTING ON CLEAN DATA")
        print("="*60)
        results = killer.analyze_healthy_model()
        return jsonify(results)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/test-degraded', methods=['POST'])
def test_degraded():
    try:
        if not model_initialized:
            return jsonify({'error': 'Model not initialized. Call /api/initialize first'}), 400
        print("\n" + "="*60)
        print("TESTING ON DEGRADED DATA")
        print("="*60)
        results = killer.analyze_degraded_model()
        return jsonify(results)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/status', methods=['GET'])
def status():
    return jsonify(killer.get_status())

@app.route('/api/alerts', methods=['GET'])
def alerts():
    return jsonify({'total_alerts': len(killer.alerts), 'alerts': killer.alerts, 'critical_alerts': sum(1 for a in killer.alerts if a.get('alert_severity') == 'critical'), 'warning_alerts': sum(1 for a in killer.alerts if a.get('alert_severity') == 'warning')})

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5003)
