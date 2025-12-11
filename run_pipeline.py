# run_pipeline.py

import time
from extract import fetch_all_cities, RAW_DIR
from transform import transform_all
from load import clean_dataframe, load_to_supabase, CSV_PATH
from etl_analysis import main as run_analysis
import pandas as pd


def run_full_pipeline():
    print("===============================================")
    print("🚀 STARTING AIR QUALITY ETL + ANALYSIS PIPELINE")
    print("===============================================")

    # ---------------------------------------------
    # 1️⃣  EXTRACT STEP
    # ---------------------------------------------
    print("\n[1] Extracting raw data...")

    results = fetch_all_cities()
    success_files = [r["raw_path"] for r in results if r.get("success") == "true"]

    if not success_files:
        print("❌ Extraction failed. No raw files created.")
        return

    print("Extracted raw files:")
    for f in success_files:
        print(" -", f)

    time.sleep(1)

    # ---------------------------------------------
    # 2️⃣  TRANSFORM STEP
    # ---------------------------------------------
    print("\n[2] Transforming data...")

    transformed_df = transform_all()

    if transformed_df is None:
        print("❌ Transform failed. No staged file created.")
        return

    print("Transform successful. Saved CSV:", CSV_PATH)

    # ---------------------------------------------
    # 3️⃣  LOAD STEP
    # ---------------------------------------------
    print("\n[3] Loading into Supabase...")

    df = pd.read_csv(CSV_PATH)
    safe_records = clean_dataframe(df)
    load_to_supabase(safe_records, table="air_quality_data")

    # ---------------------------------------------
    # 4️⃣  ANALYSIS STEP
    # ---------------------------------------------
    print("\n[4] Running analysis...")

    run_analysis()

    print("\n===============================================")
    print("🎉 PIPELINE COMPLETED SUCCESSFULLY")
    print("===============================================")


if __name__ == "__main__":
    run_full_pipeline()
