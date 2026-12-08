import numpy as np

ANOMALY_NAMES = ["Anomaly", "No-Anomaly"]
ANOMALY_THRESHOLD = 0.5

def anomaly_prob(model, x) -> tuple[np.ndarray, list[str]]:
    raw = model.predict(x, verbose=0)
    # (N,) no-anomaly probability
    p_no_normaly = raw.reshape(len(raw), -1)[:, 0]
    # (N,2): [anomaly, no-anomaly]
    prob = np.stack([1.0 - p_no_normaly, p_no_normaly], axis=1)
    idx = (p_no_normaly > ANOMALY_THRESHOLD).astype(int)
    labels = np.array(ANOMALY_NAMES)[idx].tolist()
    return prob, labels
