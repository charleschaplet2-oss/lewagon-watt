from fastapi import FastAPI
import os
# import the load model and predict functions from predict.py file
from watt.predict_ax3_anomaly import load_model, predict_ax3_anomaly

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"

import tensorflow as tf


# FastAPI instance
app = FastAPI()

#load the model (model imported using the notebook)
model = load_model("models/anomaly_noanomaly.keras")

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


@app.get("/predict")
def predict_model(module_file, delta_file):

    prediction = predict_ax3_anomaly(model,module_file, delta_file)

    return prediction
