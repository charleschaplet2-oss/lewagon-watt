from fastapi import FastAPI
# import the load model and predict functions from predict.py file
#from taxifare.predict import load_model, predict
#import pandas as pd
#from datetime import datetime

# FastAPI instance
app = FastAPI()

#load the model (model imported using the notebook)
#model = load_model("models/linreg_pipeline.joblib")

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
def predict_model(exemple: int):

    return {"fare" : exemple **2}
