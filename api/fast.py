"""
FastAPI application for serving the Solar Power Pannel Predictions Model.
"""
import os
import pandas as pd
import numpy as np
from datetime import date
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool

from watt.predict import predict, load_model, MODEL_PATH
from watt.get_openmeteo_data import get_openmeteo_data
from watt.exception import InputError
from watt.image_loader import call_model

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"


# FastAPI instance
app = FastAPI()

#load the model (model imported using the notebook)
model = load_model("models/anomaly_noanomaly.keras")

@app.exception_handler(InputError)
async def input_error_handler(request: Request, exc: InputError):
    return JSONResponse(status_code=exc.status_code,
                        content={"error": type(exc).__name__, "detail": str(exc)})
BASE_DIR = Path(__file__).resolve().parent.parent
FILE_PATH_METEO = BASE_DIR / "data" / "donnees_meteo_test.csv"


# Root endpoint
@app.get("/")
def root():
    """Root endpoint returning a greeting."""
    return {"greeting": "helloV2"}


# Dummy endpoint
@app.get("/dummy")
def dummy(number: int):
    """Dummy endpoint that returns the square of the input number."""
    return {"result": number ** 2}


@app.post("/predict_ax3")
async def predict(file: UploadFile = File(...)):
    data = await file.read()
    try:
        output = await run_in_threadpool(call_model, data)
    except Exception:
        raise HTTPException(500, "Model prediction is failed")
    return output

# Prediction endpoint
@app.get("/predict")
def predict_endpoint(
    panel_efficiency: float,
    panel_total_surface: float,
    nominal_power: float,
    plant_longitude: float,
    plant_latitude: float,
    date_deb_yyyymmdd : date, ## yyyy-mm-dd ##
    date_fin_yyyymmdd : date
):
    liste_date_heures = pd.date_range(start=date_deb_yyyymmdd, end=date_fin_yyyymmdd, freq="1h")

    input_df = pd.DataFrame({
        "panel_efficiency_percentage" : panel_efficiency,
        "panel_total_surface" : panel_total_surface,
        "nominal_power_mw" : nominal_power,
        "plant_longitude" : plant_longitude,
        "plant_latitude" : plant_latitude,
        "date_heure" : liste_date_heures
    })

    # donnees_meteo_df = pd.read_csv(FILE_PATH_METEO) ## date_heure ##
    donnees_meteo_df = get_openmeteo_data(date_deb_yyyymmdd, date_fin_yyyymmdd, plant_latitude, plant_longitude)
    donnees_meteo_df = donnees_meteo_df.rename(columns ={'time' : 'date_heure',
                                                         'temperature_2m' : 'ambient_temperature_celsius',
                                                         'shortwave_radiation' : 'ghi_irradiance_wm2',
                                                         'wind_speed_10m' : 'wind_speed_ms'})
    donnees_meteo_df["date_heure"] = pd.to_datetime(donnees_meteo_df["date_heure"]).dt.tz_localize(None)
    donnees_meteo_df = donnees_meteo_df[['date_heure', 'ambient_temperature_celsius', 'ghi_irradiance_wm2', 'wind_speed_ms']]

    X_pred = pd.merge(input_df, donnees_meteo_df,
                       on='date_heure',
                       how='inner')

    X_pred['hour_sin'] = np.sin(2 * np.pi * X_pred['date_heure'].dt.hour / 24)
    X_pred['hour_cos'] = np.cos(2 * np.pi * X_pred['date_heure'].dt.hour / 24)
            # Cycle annuel via le mois (12 mois)
    X_pred['month_sin'] = np.sin(2 * np.pi * X_pred['date_heure'].dt.month / 12)
    X_pred['month_cos'] = np.cos(2 * np.pi * X_pred['date_heure'].dt.month / 12)
            # Alternative encore plus fine que le mois : le jour de l'année (365.25 jours)
    X_pred['day_sin'] = np.sin(2 * np.pi * X_pred['date_heure'].dt.dayofyear / 365.25)
    X_pred['day_cos'] = np.cos(2 * np.pi * X_pred['date_heure'].dt.dayofyear / 365.25)

    X_pred = X_pred[['ambient_temperature_celsius', 'ghi_irradiance_wm2', 'wind_speed_ms',
       'nominal_power_mw', 'panel_efficiency_percentage', 'hour_sin',
       'hour_cos', 'month_sin', 'month_cos', 'day_sin', 'day_cos']]

    model = load_model(MODEL_PATH)

    # Use the function in our package to run the prediction
    predictions = predict(model, X_pred)
    predictions = predictions * input_df['panel_total_surface']

    # Return prediction
    return {"prediction": predictions.tolist(),
            "input" : input_df,
            "meteo" : donnees_meteo_df}
