import os
import pickle
import pandas as pd
import requests
import datetime

# --- KONFIGURASI ---
PROM_URL = "http://vm1:31960/api/v1/query_range"
PROM_QUERY = "rate(nginx_http_requests_total[30m])"

CONFIG = {
    "model_path": "models/sarima_model.pkl",
    "output_file": "data.csv"
}

def fetch_new_data(start_time, end_time):
    start_ts = start_time.timestamp()
    end_ts = end_time.timestamp()
    
    params = {
        'query': PROM_QUERY,
        'start': start_ts,
        'end': end_ts,
        'step': 1800
    }
    
    print(f"[INFO] Fetching data from {start_time} to {end_time}...")
    
    try:
        response = requests.get(PROM_URL, params=params)
        response.raise_for_status()
        data = response.json()
        
        if 'data' not in data or 'result' not in data['data'] or not data['data']['result']:
            print("[WARNING] Tidak ada data baru dari Prometheus.")
            return pd.DataFrame()
            
        values = data['data']['result'][0]['values']
        
        df = pd.DataFrame(values, columns=['Time', 'Value'])
        df['Time'] = (
            pd.to_datetime(df['Time'], unit='s', utc=True)
            .dt.tz_convert('Asia/Jakarta')
        )
        df['Value'] = pd.to_numeric(df['Value'])
        df.set_index('Time', inplace=True)
        
        return df
        
    except Exception as e:
        print(f"[ERROR] Gagal mengambil data Prometheus: {e}")
        return pd.DataFrame()

def load_existing_data(file_path):
    """Load existing data from the CSV file, if it exists."""
    if os.path.exists(file_path):
        return pd.read_csv(file_path, index_col='Time', parse_dates=True)
    return pd.DataFrame()

def save_to_csv(df, file_path):
    """Save the dataframe to CSV, appending only new data."""
    if os.path.exists(file_path):
        existing_data = load_existing_data(file_path)
        # Pastikan data baru tidak duplikat
        combined_data = pd.concat([existing_data, df]).drop_duplicates()
        combined_data.index.name = 'Time'
        combined_data.to_csv(file_path, header=True)
    else:
        df.index.name = 'Time'
        df.to_csv(file_path, header=True)

def main():
    print("--- MULAI PROSES EKSTRAKSI DATA ---")
    
    model_path = CONFIG["model_path"]
    if not os.path.exists(model_path):
        print(f"[ERROR] Model tidak ditemukan di {model_path}")
        return

    with open(model_path, 'rb') as f:
        model_results = pickle.load(f)
    current_time = pd.Timestamp.now(tz='Asia/Jakarta')
    raw_last_time = pd.to_datetime(model_results.data.dates[-1])
    last_known_time = raw_last_time.replace(tzinfo=None).tz_localize('Asia/Jakarta')

    print(f"[INFO] Data terakhir model: {last_known_time}")
    print(f"[INFO] Waktu sekarang: {current_time}")

    freq = '30min' 
    next_expected_time = last_known_time + pd.Timedelta(freq)

    if current_time < next_expected_time:
        print("[INFO] Belum ada data point baru (belum cukup 30 menit).")
    else:
        new_data_raw = fetch_new_data(last_known_time, current_time)
        
        if not new_data_raw.empty:
            target_index = pd.date_range(start=next_expected_time, end=current_time, freq=freq)
            
            if len(target_index) > 0:
                print(f"[INFO] Mengekstrak {len(target_index)} data point baru...")
                
                new_data_aligned = new_data_raw.reindex(target_index, method='nearest', tolerance=pd.Timedelta('15min'))
                new_data_aligned['Value'] = new_data_aligned['Value'].ffill().fillna(0)

                print("\n=== DATA BARU ===")
                print(new_data_aligned)
                print("=================\n")

                # Simpan data baru ke CSV hanya jika data belum ada
                save_to_csv(new_data_aligned, CONFIG['output_file'])
            else:
                 print("[INFO] Belum mencapai interval 30 menit berikutnya.")
        else:
            print("[WARNING] Tidak ada data yang bisa diekstrak.")

if __name__ == "__main__":
    main()
