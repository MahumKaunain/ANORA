import numpy as np
from sklearn.ensemble import IsolationForest

# Example baseline data (normal behavior)
baseline_data = np.array([
    [9.7, 12],   # normal movement morning
    [9.6, 14],
    [9.8, 16],
    [9.7, 18],
    [9.6, 20],
])

# Train anomaly model
model = IsolationForest(contamination=0.2)
model.fit(baseline_data)


def detect_anomaly(accel_magnitude, hour):

    input_data = np.array([[accel_magnitude, hour]])

    prediction = model.predict(input_data)

    if prediction[0] == -1:
        return "NORMAL"
    else:
        return "ANOMALY"