# DepShield, ML Runtime and Analysis Pipeline

This part implements the runtime dependency analysis pipeline for npm packages.

## What this part covers

- Reads uploaded `package.json`
- Extracts direct dependencies
- Loads package metadata from:
  - synthetic demo dataset if available
  - npm registry otherwise
- Builds timeline features
- Builds maintainer features
- Merges features into model input rows
- Loads the trained Isolation Forest model from `artifacts/`
- Scores each package
- Aggregates version-level scores into package-level risk
- Classifies packages as:
  - Safe
  - Suspicious
  - High Risk
- Generates explanations for risky packages

## Included runtime artifacts

The trained model files are already included:

artifacts/isolation_forest.joblib  
artifacts/scaler.joblib  
artifacts/runtime_config.json

---

## Setup

pip install -r requirements.txt

## Run the API

uvicorn main:app --reload

Open:
http://127.0.0.1:8000/docs

## Test the analyzer

Use endpoint:
POST /analyze

Upload:
demo_package.json

The response returns package-level risk results.

## Demo note

Some packages are loaded from:
test_data/timeline_attacked.json

These contain synthetic attack behavior injected into real npm package histories for demonstration.

Packages not found in the demo dataset are fetched from the npm registry.

## Main flow

package.json  
→ dependency extraction  
→ metadata loading  
→ timeline feature generation  
→ maintainer feature generation  
→ feature merge  
→ model scoring  
→ package-level risk aggregation  
→ explanation generation  
→ API response
