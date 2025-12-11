from __future__ import annotations
import json
import os
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

import pandas as pd

# Directories
RAW_DIR = Path(os.getenv("RAW_DIR", Path(__file__).resolve().parents[0] / "data" / "raw"))
STAGED_DIR = Path(os.getenv("STAGED_DIR", Path(__file__).resolve().parents[0] / "data" / "staged"))
STAGED_DIR.mkdir(parents=True, exist_ok=True)


# ----------------------------
# Helpers
# ----------------------------

def _extract_city_from_filename(filename: str) -> str:
    """Extracts city name from 'city_raw_timestamp.json'"""
    return filename.split("_raw_")[0]


def _load_raw_json() -> List[Dict[str, Any]]:
    """Load all raw JSON files."""
    records = []
    for file in RAW_DIR.glob("*.json"):
        try:
            with open(file, "r", encoding="utf-8") as f:
                payload = json.load(f)
                city = _extract_city_from_filename(file.name)
                records.append({"city": city, "payload": payload})
        except Exception as e:
            print(f"⚠️ Failed reading {file}: {e}")
    return records


def _transform_single_city(city: str, payload: Dict[str, Any]) -> pd.DataFrame:
    """Flatten hourly data of one city."""

    hourly = payload.get("hourly", {})
    if not hourly:
        return pd.DataFrame()

    df = pd.DataFrame(hourly)

    # Add city column
    df["city"] = city

    # Required columns (add if missing)
    required_cols = [
        "time", "pm10", "pm2_5", "carbon_monoxide",
        "nitrogen_dioxide", "sulphur_dioxide", "ozone", "uv_index"
    ]

    for col in required_cols:
        if col not in df:
            df[col] = None

    # Convert time → datetime
    df["time"] = pd.to_datetime(df["time"], errors="coerce")

    # Convert pollutant columns to numeric
    pollutant_cols = [
        "pm10", "pm2_5", "carbon_monoxide",
        "nitrogen_dioxide", "sulphur_dioxide", "ozone", "uv_index"
    ]

    for col in pollutant_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Remove rows where ALL pollutants are missing
    df = df.dropna(subset=pollutant_cols, how="all")

    # ----------------------------
    # Feature Engineering
    # ----------------------------

    # AQI Category based on PM2.5
    def pm25_to_aqi(x):
        if pd.isna(x):
            return "Unknown"
        if x <= 50:
            return "Good"
        if x <= 100:
            return "Moderate"
        if x <= 200:
            return "Unhealthy"
        if x <= 300:
            return "Very Unhealthy"
        return "Hazardous"

    df["aqi_category"] = df["pm2_5"].apply(pm25_to_aqi)

    # Pollution Severity Score
    df["severity_score"] = (
        (df["pm2_5"] * 5) +
        (df["pm10"] * 3) +
        (df["nitrogen_dioxide"] * 4) +
        (df["sulphur_dioxide"] * 4) +
        (df["carbon_monoxide"] * 2) +
        (df["ozone"] * 3)
    )

    # Risk Classification
    def classify_risk(score):
        if pd.isna(score):
            return "Unknown"
        if score > 400:
            return "High Risk"
        if score > 200:
            return "Moderate Risk"
        return "Low Risk"

    df["risk_level"] = df["severity_score"].apply(classify_risk)

    # Hour of day
    df["hour"] = df["time"].dt.hour

    return df


# ----------------------------
# Main transformation function
# ----------------------------

def transform_all():
    items = _load_raw_json()
    frames = []

    for item in items:
        city = item["city"]
        payload = item["payload"]

        df = _transform_single_city(city, payload)
        if not df.empty:
            frames.append(df)
        else:
            print(f"⚠️ No usable hourly data for {city}")

    if not frames:
        print("❌ No data found to transform.")
        return None

    final_df = pd.concat(frames, ignore_index=True)

    # Save result
    output_path = STAGED_DIR / "air_quality_transformed.csv"
    final_df.to_csv(output_path, index=False)

    print("\n✅ TRANSFORMATION COMPLETE!")
    print(f"📄 Saved → {output_path}")
    print(f"📊 Rows: {len(final_df)}")

    return final_df


if __name__ == "__main__":
    transform_all()
