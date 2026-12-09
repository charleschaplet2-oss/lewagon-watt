from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
import os
# import the load model and predict functions from predict.py file
from watt.predict_ax3_anomaly import load_model
from watt.exception import InputError
from watt.image_loader import call_model


os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"

import tensorflow as tf


# FastAPI instance
app = FastAPI()

#load the model (model imported using the notebook)
model = load_model("models/anomaly_noanomaly.keras")

@app.exception_handler(InputError)
async def input_error_handler(request: Request, exc: InputError):
    return JSONResponse(status_code=exc.status_code,
                        content={"error": type(exc).__name__, "detail": str(exc)})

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


@app.post("/predict_ax3")
async def predict(file: UploadFile = File(...)):
    data = await file.read()
    try:
        output = await run_in_threadpool(call_model, data)
    except Exception:
        raise HTTPException(500, "Model prediction is failed")
    return output
