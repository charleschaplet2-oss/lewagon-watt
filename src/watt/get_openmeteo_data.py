from datetime import timedelta
import pandas as pd
import requests


def get_openmeteo_data(
    start_date: pd.Timestamp | str,
    end_date: pd.Timestamp | str,
    latitude: float,
    longitude: float,
    tilt: float | None = None,
    azimuth: float | None = None):

    """Charge les données horaires Open-Meteo"""
    start_dt = pd.Timestamp(start_date)
    end_dt = pd.Timestamp(end_date)

    # Uniformisation en UTC pour éviter toute erreur tz-naive vs tz-aware
    if start_dt.tzinfo is None:
        start_dt = start_dt.tz_localize("UTC")
    else:
        start_dt = start_dt.tz_convert("UTC")

    if end_dt.tzinfo is None:
        end_dt = end_dt.tz_localize("UTC")
    else:
        end_dt = end_dt.tz_convert("UTC")

    if start_dt > end_dt:
        raise ValueError("start_date doit être antérieure ou égale à end_date.")

    now_dt = pd.Timestamp.now(tz="UTC")
    three_months_ago = now_dt - timedelta(days=90)
    max_forecast_date = now_dt + timedelta(days=14)

    # Choix de l'endpoint selon la période demandée
    if end_dt > max_forecast_date:
        print("The forecast is only up to 2 weeks in advance.")
        return None
    elif start_dt < three_months_ago:
        # Données historiques / récentes consolidées (historical forecast API)
        url = "https://historical-forecast-api.open-meteo.com/v1/forecast"
    else:
        # Prévisions / données récentes via l'API forecast standard
        url = "https://api.open-meteo.com/v1/forecast"

    params: dict = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start_dt.strftime("%Y-%m-%d"),
        "end_date": end_dt.strftime("%Y-%m-%d"),
        "hourly": [
            "temperature_2m",
            "shortwave_radiation",       # GHI (W/m²)
            "direct_radiation",          # Rayonnement direct (W/m²)
            "diffuse_radiation",         # DIF (W/m²)
            "direct_normal_irradiance",  # DNI (W/m²)
            "wind_speed_10m",
            "cloud_cover",
            "global_tilted_irradiance",
        ],
        "timezone": "UTC",
    }

    if tilt is not None:
        params["tilt"] = tilt
    if azimuth is not None:
        params["azimuth"] = azimuth

    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    payload = response.json()

    df_meteo = pd.DataFrame(payload["hourly"])
    df_meteo["time"] = pd.to_datetime(df_meteo["time"], utc=True)

    return df_meteo
