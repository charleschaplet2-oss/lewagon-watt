"""
FastAPI application for serving the Solar Power Pannel Predictions Model.
"""

import os
import pandas as pd
from fastapi import FastAPI
from src.watt.predict import predict, load_model, MODEL_PATH
from datetime import date
import joblib
from pathlib import Path
import numpy as np


# FastAPI instance
app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent.parent
FILE_PATH_METEO = BASE_DIR / "data" / "donnees_meteo_test.csv"


# Root endpoint
@app.get("/")
def root():
    """Root endpoint returning a greeting."""
    return {"greeting": "hello"}


# Dummy endpoint
@app.get("/dummy")
def dummy(number: int):
    """Dummy endpoint that returns the square of the input number."""
    return {"result": number ** 2}


# Prediction endpoint
@app.get("/predict")
def predict_endpoint(
    pannel_efficiency: float,
    panel_total_surface: float,
    nominal_power: float,
    plant_longitude: float,
    plant_latitude: float,
    date_deb: date, ## yyyy-mm-dd ##
    date_fin: date
):
    liste_date_heures = pd.date_range(start=date_deb, end=date_fin, freq="1h")

    input_df = pd.DataFrame({
        "panel_efficiency_percentage" : pannel_efficiency,
        "panel_total_surface" : panel_total_surface,
        "nominal_power_mw" : nominal_power,
        "plant_longitude" : plant_longitude,
        "plant_latitude" : plant_latitude,
        "date_heure" : liste_date_heures
    })

    donnees_meteo_df = pd.read_csv(FILE_PATH_METEO) ## date_heure ##
    donnees_meteo_df["date_heure"] = pd.to_datetime(donnees_meteo_df["date_heure"]).dt.tz_localize(None)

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
    return {"prediction": predictions.tolist()}
