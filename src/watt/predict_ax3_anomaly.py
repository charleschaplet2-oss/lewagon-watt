"""
This module loads a trained CNN model and makes predictions Anomaly/No-Anomaly on new data.
"""
import numpy as np
from PIL import Image
import os

os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"

import tensorflow as tf

CLASSES = ["Anomaly", "No-Anomaly"]
MODEL_PATH = "anomaly_noanomaly.keras"
IMG_SIZE = (128, 128)

def load_model(model_path: str):
    """Load a trained model from the specified file path."""
    #    with open(model_path, "rb") as f:
    # joblib.load(f)
    return tf.keras.models.load_model(model_path, compile=False)

def preprocess_images(module_file, delta_file) -> np.ndarray:
    """Transform two images (module, delta) in (1, 128, 128, 2) uint8 format."""
    with Image.open(module_file) as im_mod:
        mod_img = im_mod.convert("L").resize(IMG_SIZE, Image.Resampling.BILINEAR)

    with Image.open(delta_file) as im_dlt:
        dlt_img = im_dlt.convert("L").resize(IMG_SIZE, Image.Resampling.BILINEAR)

    pair = np.stack(
        [np.asarray(mod_img, dtype="uint8"), np.asarray(dlt_img, dtype="uint8")],
        axis=-1,
    )
    return np.expand_dims(pair, axis=0)

def predict_ax3_anomaly(model, module_file, delta_file) -> dict:
    """Execute the preprocessing and the prediction on a pair of images."""
    X = preprocess_images(module_file, delta_file)
    proba_no_anomaly = float(model.predict(X, verbose=0)[0][0])
    pred_idx = int(proba_no_anomaly > 0.5)

    return {
        "prediction": CLASSES[pred_idx],
        "probability_anomaly": round(1.0 - proba_no_anomaly, 4),
    }

if __name__ == "__main__":

    module_path="data/ax3/data/MODULE/No-Anomaly/13357_module.png"
    delta_path="data/ax3/data/DELTAT/No-Anomaly/13357_delta.png"

    model = load_model("models/anomaly_noanomaly.keras")

    print(predict_ax3_anomaly(model, module_path, delta_path))
