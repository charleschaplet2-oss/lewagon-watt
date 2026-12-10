import io
import argparse
from enum import Enum
import numpy as np
import tensorflow as tf
from watt.exception import InvalidNpzFileError, InvalidShapeError
from watt.model_anomaly import anomaly_prob
from watt.model_fault import fault_prob

model_1 = tf.keras.models.load_model("models/anomaly_noanomaly.keras", compile=False)
model_2 = tf.keras.models.load_model("models/panel_fault.keras", compile=False)

class ModelType(Enum):
    STEP_ONE = 1,
    STEP_TWO = 2

def load_npy_bytes(data: bytes):
    try:
        with np.load(io.BytesIO(data), allow_pickle=False) as loader:
            missing = {"X_mod", "X_del"} - set(loader.files)
            if missing:
                raise InvalidNpzFileError(f"npz missing fileds: {missing}")
            xm, xd = loader["X_mod"], loader["X_del"]
    except InvalidNpzFileError:
        raise
    except Exception as err:
        raise InvalidNpzFileError("unable to parse the npz file") from err

    if xm.ndim == 2:
        xm, xd = xm[None], xd[None]
    if xm.ndim != 3 or xm.shape != xd.shape:
        raise InvalidShapeError(
            f"Wrong shape: X_mod {xm.shape}, X_del {xd.shape}, which should be (N, H, W)")
    ids = np.arange(len(xm))
    return xm, xd, ids

def preprocess(model_type: ModelType, xm: np.ndarray, xd: np.ndarray) -> np.ndarray:
    xm = xm.astype(np.float32)[..., None]
    xd = xd.astype(np.float32)[..., None]
    if model_type == ModelType.STEP_ONE:
        x = np.concatenate([xm, xd], axis=-1)
        image_sz = 128
    else:
        x = np.concatenate([xm, xm, xm], axis=-1)
        image_sz = 224
    if x.shape[1:3] != (image_sz, image_sz):
        x = tf.image.resize(x, (image_sz, image_sz)).numpy()
    return x

def image_processing(data: bytes, model_type: ModelType, mask=None):
    xm, xd, ids = load_npy_bytes(data)
    if mask is not None:
        mask = np.asarray(mask, dtype=bool)
        xm, xd, ids = xm[mask], xd[mask], ids[mask]
    X = preprocess(model_type, xm, xd)
    return X, ids

def call_model(data: bytes):
    # call model 1
    X_1, ids = image_processing(data, ModelType.STEP_ONE)
    prob, labels = anomaly_prob(model_1, X_1)
    # filter the no-anomaly data
    is_anom = np.array(labels) != "No-Anomaly"
    # call model 2
    X_2, _ = image_processing(data, ModelType.STEP_TWO, is_anom)
    prob_2, labels_2 = fault_prob(model_2, X_2)
    # prepare output
    final_labels = np.array(labels, dtype=object)
    final_conf = prob.max(axis=1)
    if is_anom.any():
        final_labels[is_anom] = labels_2
        final_conf[is_anom] = prob_2.max(axis=1)
    return [
        {
            "id": id.item() if hasattr(id, "item") else id,
            "category": str(lab),
            "probability": f"{c:.0%}",
        }
        for id, lab, c in zip(ids, final_labels, final_conf)
    ]

if __name__ == "__main__":

    ap = argparse.ArgumentParser()
    ap.add_argument("npz")
    ap.add_argument("--compare-labels", action="store_true",
                    help="if the npz contains y (5-class fault labels), report stage-2 accuracy")
    args = ap.parse_args()

    with open(args.npz, "rb") as f:
        data = f.read()
        print(call_model(data))
