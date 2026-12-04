"""
This module loads a trained machine learning model and makes predictions on new data.
"""

# Import necessary libraries
# $CHALLENGIFY_BEGIN
import joblib
import pandas as pd
from pathlib import Path


from sklearn import set_config
set_config(transform_output="pandas")
# $CHALLENGIFY_END

BASE_DIR = Path(__file__).resolve().parent.parent.parent
MODEL_PATH = BASE_DIR / "models" / "rfr_model.joblib"

def load_model(model_path: str):
    """Load a trained model from the specified file path."""
    # $CHALLENGIFY_BEGIN
    model = joblib.load(model_path)
    return model
    # $CHALLENGIFY_END

def predict(model, data):
    """Make predictions using the loaded model and input data."""
    # $CHALLENGIFY_BEGIN
    predictions = model.predict(data)
    return predictions
    # $CHALLENGIFY_END


if __name__ == "__main__":
    # Example usage
    model = load_model(MODEL_PATH)

    # Sample input data
    sample_data = pd.DataFrame({
        "ambient_temperature_celsius": [22.4],
        "ghi_irradiance_wm2": [450.0],
        "wind_speed_ms": [1.7],
        "nominal_power_mw": [2.73],
        "panel_efficiency_percentage": [21.03],
        "hour_sin": [0.5],
        "hour_cos": [0.866],
        "month_sin": [0.0],
        "month_cos": [1.0],
        "day_sin": [-0.45],
        "day_cos": [0.89]
    })

    # Run predictions
    predictions = predict(model, sample_data)

    print("Predictions:", predictions)
