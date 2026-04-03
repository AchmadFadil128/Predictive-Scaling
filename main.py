import os
import pickle
import pandas as pd
import csv
from scale import cmd_scale_up, cmd_scale_down

MODEL_PATH = "models/sarima_model.pkl"
DATA_FILE = "data.csv"
LOG_FILE = "logs.csv"

THRESHOLDS = {
    "up": 120,
    "down": 50
}

def load_model():
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError("[ERROR] Model tidak ditemukan")
    with open(MODEL_PATH, 'rb') as f:
        return pickle.load(f)

def load_latest_data():
    if not os.path.exists(DATA_FILE):
        raise FileNotFoundError("[ERROR] Fail data.csv belum tersedia")

    df = pd.read_csv(DATA_FILE, index_col='Time', parse_dates=True)

    if df.empty:
        raise ValueError("[ERROR] Fail data.csv kosong")

    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)

    return df

def log_result(timestamp, value, decision):
    file_exists = os.path.isfile(LOG_FILE)
    with open(LOG_FILE, 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['Time', 'Prediction', 'Decision'])
        writer.writerow([timestamp, f"{value:.2f}", decision])

def main():
    print("--- START FORECAST ---")

    model = load_model()
    data = load_latest_data()

    last_known = pd.to_datetime(model.data.dates[-1])
    
    print(f"[INFO] Model terakhir sampai: {last_known}")
    new_data = data[data.index > last_known]

    if not new_data.empty:
        model = model.append(
            new_data['Value'],
            refit=False
        )
        print(f"[INFO] Model di-update dengan {len(new_data)} data baru")
    else:
        print("[INFO] Tidak ada data baru untuk di-append")

    pred = model.forecast(steps=1).iloc[0]
    now = pd.Timestamp.now(tz='Asia/Jakarta')

    print(f"[RESULT] Prediksi: {pred:.2f}")

    decision = "NO CHANGE"

    if pred > THRESHOLDS["up"]:
        decision = "SCALE UP"
        cmd_scale_up()
    elif pred < THRESHOLDS["down"]:
        decision = "SCALE DOWN"
        cmd_scale_down()

    print(f"[DECISION] {decision}")

    log_result(now, pred, decision)

if __name__ == "__main__":
    main()
