import numpy as np

CLASS_NAMES = ["Cell-Defect", "Diode", "Hot-Spot", "Obstruction", "Offline-Module"]

def fault_prob(model, x) -> np.ndarray:
    prob = model.predict(x, verbose=0)
    idx = prob.argmax(axis=1)
    labels = [CLASS_NAMES[i] for i in idx]
    return prob, labels
