"""
FastAPI application for serving the Solar Power Pannel Predictions Model.
"""
import os
import pandas as pd
from fastapi import FastAPI
from src.watt.predict import predict, load_model, MODEL_PATH
from datetime import date, timedelta
import joblib
from pathlib import Path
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
async def predict_ax3(file: UploadFile = File(...)):
    data = await file.read()
    try:
        output = await run_in_threadpool(call_model, data)
    except Exception:
        raise HTTPException(500, "Model prediction is failed")
    return output

# Prediction endpoint
@app.get("/predict_ax1")
def predict_endpoint(
    panel_efficiency_ratio: float,
    panel_total_surface_m2: float,
    nominal_power_MW: float,
    type_TRACKED_FIXED: str,
    plant_longitude: float,
    plant_latitude: float,
    date_deb_yyyymmdd : date, ## yyyy-mm-dd ##
    date_fin_yyyymmdd : date
):
    liste_date_heures = pd.date_range(start=date_deb_yyyymmdd, end=date_fin_yyyymmdd + timedelta(days=1), freq="1h")
    liste_date_heures = liste_date_heures[:-1]

    # Dataframe des données techniques
    input_df = pd.DataFrame({
        "panel_efficiency_percentage" : panel_efficiency_ratio,
        "panel_total_surface" : panel_total_surface_m2,
        "nominal_power_mw" : nominal_power_MW,
        "structure_type" : type_TRACKED_FIXED,
        "plant_longitude" : plant_longitude,
        "plant_latitude" : plant_latitude,
        "date_heure" : liste_date_heures
    })

    # Dataframe des données météo
    donnees_meteo_df = get_openmeteo_data(date_deb_yyyymmdd, date_fin_yyyymmdd, plant_latitude, plant_longitude)
    donnees_meteo_df["time"] = pd.to_datetime(donnees_meteo_df["time"]).dt.tz_localize(None)
    donnees_meteo_df = donnees_meteo_df[['time', \
        'temperature_2m', 'shortwave_radiation', 'wind_speed_10m',\
        'direct_normal_irradiance', 'diffuse_radiation','cloud_cover']]

    # merge des dataframe technique et météo
    X_pred = pd.merge(input_df, donnees_meteo_df,
                       left_on='date_heure',
                       right_on='time',
                       how='inner')

    # Préparation des colonnes pour avoir X_pred
        # Cyclisation des heures (24h)
    X_pred['hour_sin'] = np.sin(2 * np.pi * X_pred['date_heure'].dt.hour / 24)
    X_pred['hour_cos'] = np.cos(2 * np.pi * X_pred['date_heure'].dt.hour / 24)
        # Cyclisation des mois (12 mois)
    X_pred['month_sin'] = np.sin(2 * np.pi * X_pred['date_heure'].dt.month / 12)
    X_pred['month_cos'] = np.cos(2 * np.pi * X_pred['date_heure'].dt.month / 12)
        # Cyclisation des jours de l'année (365.25 jours)
    X_pred['day_sin'] = np.sin(2 * np.pi * X_pred['date_heure'].dt.dayofyear / 365.25)
    X_pred['day_cos'] = np.cos(2 * np.pi * X_pred['date_heure'].dt.dayofyear / 365.25)
        # fonction de préparation des données
    def preparer_features(df_in):
        """Fonction unique de feature engineering applicable à train et test sans fuite."""
        df = df_in.copy()
        df = df.sort_values(['date_heure']).reset_index(drop=True)

        # 1. Surface active en m² et plafond AC surfacique (W/m²)
        surface_m2 = df['panel_total_surface']
        df['max_ac_wm2'] = (df['nominal_power_mw'] * 1e6) / surface_m2

        # 2. Réalignement temporel météo (-30 min) par centrale
        meteo_cols = [
            'shortwave_radiation', 'direct_normal_irradiance', 'diffuse_radiation',
            'temperature_2m', 'wind_speed_10m', 'cloud_cover'
        ]
        for col in meteo_cols:
            df[f'{col}_aligne'] = 0.5 * (df[col] + df[col].shift(-1))
            df[f'{col}_aligne'] = df[f'{col}_aligne'].fillna(df[col])

        # 3. Variables physiques
        eff_ratio = np.where(
            df['panel_efficiency_percentage'] > 1,
            df['panel_efficiency_percentage'] / 100.0,
            df['panel_efficiency_percentage']
        )
        df['eff_ratio'] = eff_ratio
        df['T_cell_est'] = df['temperature_2m_aligne'] + df['shortwave_radiation_aligne'] / (25.0 + 6.84 * df['wind_speed_10m_aligne'])
        df['irradiance_bifaciale_est'] = df['shortwave_radiation_aligne'] + 0.10 * df['diffuse_radiation_aligne']
        df['dc_ac_ratio'] = (surface_m2 * eff_ratio * 1000) / (df['nominal_power_mw'] * 1e6)
        df['structure_type'] = df['structure_type'].fillna('UNKNOWN').astype(str)

        ## 4. Cibles
        #df['power_m2'] = df['total_active_power_w'] / surface_m2
        #df['target_norm'] = df['power_m2'] / eff_ratio

        return df

        # Préparation des données
    df = preparer_features(X_pred)

        # construction de X_pred
    num_features_to_scale = [
    'shortwave_radiation_aligne', 'direct_normal_irradiance_aligne',
    'diffuse_radiation_aligne', 'irradiance_bifaciale_est',
    'temperature_2m_aligne', 'wind_speed_10m_aligne',
    'cloud_cover_aligne', 'T_cell_est', 'max_ac_wm2', 'dc_ac_ratio'
    ]
    cyclic_features = ['hour_sin', 'hour_cos', 'month_sin', 'month_cos', 'day_sin', 'day_cos']
    cat_features = ['structure_type']
    all_features = num_features_to_scale + cyclic_features + cat_features
    X_pred = df[all_features]

    # chargement du modèle
    model = load_model(MODEL_PATH)

    # Use the function in our package to run the prediction
    predictions = predict(model, X_pred)
    predictions = predictions * input_df['panel_total_surface']

    # Prédiction directe en W/m²
    seuil_nuit = 10.0
    pred_norm = np.clip(model.predict(X_pred), 0.0, None)
    power_pred_m2 = np.where(
        X_pred['shortwave_radiation_aligne'] > seuil_nuit,
        pred_norm * df['eff_ratio'].to_numpy(),
        0.0
    )
    # Plafonnement physique par la capacité AC surfacique de l'onduleur
    power_pred_m2 = np.minimum(power_pred_m2, X_pred['max_ac_wm2'].to_numpy())
    power_pred_m2 = power_pred_m2 * input_df['panel_total_surface']

    # Return prediction
    return {"prediction": power_pred_m2.tolist(),
        "input_df": input_df.to_dict(orient="records"),
        "donnees_meteo_df": donnees_meteo_df.to_dict(orient="records")}
