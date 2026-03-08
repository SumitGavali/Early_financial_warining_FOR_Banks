# ============================================
# app.py - EWIE Flask Application (FIXED)
# ============================================

from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import numpy as np
import joblib
import os
from datetime import datetime
import uuid
import warnings
warnings.filterwarnings('ignore')

# Try importing sklearn with better error message
try:
    import sklearn
    print(f"✅ scikit-learn version: {sklearn.__version__}")
except ImportError as e:
    print("❌ scikit-learn not installed. Run: pip install scikit-learn")
    exit(1)

app = Flask(__name__)

# Configuration
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['RESULTS_FOLDER'] = 'results'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max

# Create folders if they don't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['RESULTS_FOLDER'], exist_ok=True)

# ============================================
# LOAD YOUR TRAINED MODEL
# ============================================
MODEL_PATH = 'ewie_production_model.pkl'  # Your model file

print("\n" + "="*60)
print("🔍 LOADING MODEL...")
print("="*60)

try:
    # Check if model file exists
    if not os.path.exists(MODEL_PATH):
        print(f"❌ Model file not found: {MODEL_PATH}")
        print("   Please ensure 'ewie_production_model.pkl' is in the current folder")
        model = None
        feature_cols = []
    else:
        # Load the model
        model = joblib.load(MODEL_PATH)
        print(f"✅ Model loaded successfully")
        print(f"   Type: {type(model).__name__}")
        
        # Try to get feature names
        try:
            if hasattr(model, 'feature_names_in_'):
                feature_cols = model.feature_names_in_.tolist()
                print(f"✅ Found {len(feature_cols)} features from model")
            else:
                # If model doesn't store feature names, you need to provide them
                print("⚠️  Model doesn't store feature names")
                # Use your training features - UPDATE THESE WITH YOUR ACTUAL FEATURES
                feature_cols = [
                    'Credit_Score', 'enq_L3m', 'enq_L6m', 'enq_L12m',
                    'time_since_recent_enq', 'pct_PL_enq_L6m_of_L12m',
                    'pct_PL_enq_L6m_of_ever', 'PL_enq_L6m', 'Age_Oldest_TL',
                    'PL_enq_L12m', 'pct_tl_open_L6M', 'pct_tl_closed_L6M',
                    'Tot_TL_closed_L12M', 'pct_tl_closed_L12M', 'Tot_Missed_Pmnt',
                    'CC_TL', 'Home_TL', 'PL_TL', 'Secured_TL', 'Unsecured_TL',
                    'Other_TL', 'Age_Oldest_TL', 'Age_Newest_TL',
                    'time_since_recent_payment', 'max_recent_level_of_deliq',
                    'num_deliq_6_12mts', 'num_times_60p_dpd', 'num_std_12mts',
                    'num_sub', 'num_sub_6mts', 'num_sub_12mts', 'num_dbt',
                    'num_dbt_12mts', 'num_lss', 'recent_level_of_deliq',
                    'CC_enq_L12m', 'PL_enq_L12m', 'time_since_recent_enq',
                    'enq_L3m', 'NETMONTHLYINCOME', 'Time_With_Curr_Empr',
                    'CC_Flag', 'PL_Flag', 'pct_PL_enq_L6m_of_ever',
                    'pct_CC_enq_L6m_of_ever', 'HL_Flag', 'GL_Flag',
                    'MARITALSTATUS', 'EDUCATION', 'GENDER'
                ]
                print(f"✅ Using default feature list: {len(feature_cols)} features")
        except Exception as e:
            print(f"⚠️  Could not get feature names: {e}")
            feature_cols = []
            
except Exception as e:
    print(f"❌ Error loading model: {e}")
    model = None
    feature_cols = []

# ============================================
# STATIC STATISTICS FROM YOUR ANALYSIS
# ============================================
STATS = {
    'total_customers': 51336,
    'risk_percentage': 25.1,
    'accuracy': 98.3,
    'risk_crores': 643,
    'critical_count': 9809,
    'high_count': 3058,
    'medium_count': 4194,
    'low_count': 34275,
    'top_features': [
        {'name': 'Credit Score', 'weight': 48},
        {'name': 'Recent Enquiries', 'weight': 8.7},
        {'name': '6-month Activity', 'weight': 4.5},
        {'name': 'Loan Repayment History', 'weight': 3.8},
        {'name': 'Debt-to-Income Ratio', 'weight': 3.2}
    ]
}

print("\n" + "="*60)
print(f"📊 Portfolio Stats: {STATS['total_customers']:,} customers")
print(f"🎯 Model loaded: {'✅' if model else '❌'}")
print(f"🔧 Features expected: {len(feature_cols)}")
print("="*60 + "\n")

# ============================================
# ROUTES
# ============================================

@app.route('/')
def home():
    """Render the main page"""
    return render_template('index.html', stats=STATS)

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy', 
        'model_loaded': model is not None,
        'features_count': len(feature_cols)
    })

@app.route('/api/analyze', methods=['POST'])
def analyze():
    """Analyze uploaded CSV file"""
    if model is None:
        return jsonify({'error': 'Model not loaded. Please check server logs.'}), 500
        
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not file.filename.endswith('.csv'):
        return jsonify({'error': 'Please upload a CSV file'}), 400
    
    try:
        # Generate unique ID for this analysis
        analysis_id = str(uuid.uuid4())[:8]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save uploaded file
        upload_path = os.path.join(app.config['UPLOAD_FOLDER'], f'upload_{analysis_id}.csv')
        file.save(upload_path)
        
        # Read CSV
        df = pd.read_csv(upload_path)
        print(f"📊 Processing {len(df)} rows from {file.filename}")
        print(f"   Columns found: {df.columns.tolist()[:10]}...")
        
        # Prepare features for prediction
        X_new = pd.DataFrame(index=range(len(df)), columns=feature_cols)
        
        # Fill available features
        available_features = [col for col in feature_cols if col in df.columns]
        missing_features = [col for col in feature_cols if col not in df.columns]
        
        print(f"   ✅ Available features: {len(available_features)}")
        print(f"   ⚠️  Missing features: {len(missing_features)}")
        
        for col in available_features:
            X_new[col] = df[col].values
        
        for col in missing_features:
            X_new[col] = 0
        
        # Handle nulls
        X_new = X_new.fillna(0)
        
        # Generate predictions
        risk_scores = model.predict_proba(X_new)[:, 1]
        
        # Create results dataframe
        results = pd.DataFrame({
            'customer_id': df.get('customer_id', range(len(df))),
            'risk_score': risk_scores,
            'risk_tier': pd.cut(risk_scores, 
                                bins=[0, 0.2, 0.4, 0.7, 1],
                                labels=['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'])
        })
        
        # Calculate statistics
        tier_counts = results['risk_tier'].value_counts()
        critical_count = tier_counts.get('CRITICAL', 0)
        high_count = tier_counts.get('HIGH', 0)
        medium_count = tier_counts.get('MEDIUM', 0)
        low_count = tier_counts.get('LOW', 0)
        
        print(f"   📊 Results: CRITICAL={critical_count}, HIGH={high_count}, MEDIUM={medium_count}, LOW={low_count}")
        
        # Save full results
        results_path = os.path.join(app.config['RESULTS_FOLDER'], f'results_{analysis_id}.csv')
        results.to_csv(results_path, index=False)
        
        # Save critical alerts
        critical_df = results[results['risk_tier'] == 'CRITICAL'].copy()
        if len(critical_df) > 0:
            critical_df['action_deadline'] = (datetime.now() + pd.Timedelta(days=3)).strftime('%Y-%m-%d')
            critical_df['call_to_action'] = critical_df['risk_score'].apply(
                lambda x: "🔴 IMMEDIATE LEGAL: Freeze limits" if x >= 0.9 else "🔴 FIELD VISIT: Schedule within 48h"
            )
            critical_path = os.path.join(app.config['RESULTS_FOLDER'], f'critical_{analysis_id}.csv')
            critical_df.to_csv(critical_path, index=False)
        
        # Prepare response
        response = {
            'analysis_id': analysis_id,
            'records_processed': len(df),
            'statistics': {
                'critical': int(critical_count),
                'high': int(high_count),
                'medium': int(medium_count),
                'low': int(low_count),
                'critical_percent': round(critical_count/len(df)*100, 1) if len(df) > 0 else 0
            },
            'download_urls': {
                'full_results': f'/api/download/results_{analysis_id}.csv',
                'critical_alerts': f'/api/download/critical_{analysis_id}.csv' if len(critical_df) > 0 else None
            }
        }
        
        return jsonify(response)
        
    except Exception as e:
        print(f"❌ Error processing file: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/download/<filename>')
def download(filename):
    """Download result files"""
    file_path = os.path.join(app.config['RESULTS_FOLDER'], filename)
    if os.path.exists(file_path):
        return send_file(file_path, as_attachment=True)
    return jsonify({'error': 'File not found'}), 404

@app.route('/api/sample/critical')
def sample_critical():
    """Get sample critical alerts for demo"""
    try:
        # Try to load from existing file
        sample_path = 'sales_demo_critical.csv'
        if os.path.exists(sample_path):
            df = pd.read_csv(sample_path)
        else:
            # Create sample from your data
            df = pd.DataFrame({
                'Customer_ID': [f'CUST_{i:05d}' for i in range(1, 11)],
                'Risk_Score': [0.95, 0.92, 0.89, 0.87, 0.85, 0.83, 0.81, 0.79, 0.77, 0.75],
                'Risk_Level': ['CRITICAL'] * 10,
                'Action_Required': ['Immediate Contact'] * 10,
                'Deadline': [(datetime.now() + pd.Timedelta(days=3)).strftime('%Y-%m-%d')] * 10
            })
        
        return jsonify(df.head(5).to_dict(orient='records'))
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/contact', methods=['POST'])
def contact():
    """Handle contact form submission"""
    data = request.json
    print(f"📧 Contact form submission: {data}")
    # Here you would send email or save to database
    return jsonify({'status': 'success', 'message': 'Thank you for contacting us'})

# ============================================
# MAIN
# ============================================
if __name__ == '__main__':
    print("\n" + "="*60)
    print("🚀 EWIE FLASK APPLICATION STARTING...")
    print("="*60)
    print("\n🌐 Server running at:")
    print("   → http://127.0.0.1:5000")
    print("   → http://localhost:5000")
    print("\n📁 Upload folder: uploads/")
    print("📁 Results folder: results/")
    print("\n⚠️  Press CTRL+C to stop the server")
    print("="*60 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)