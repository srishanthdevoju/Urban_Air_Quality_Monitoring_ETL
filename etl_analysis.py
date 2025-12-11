from __future__ import annotations
import os
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from dotenv import load_dotenv

load_dotenv()

# --------------------------------------------------------
# Directories
# --------------------------------------------------------
STAGED_DIR = Path(os.getenv("STAGED_DIR", Path(__file__).resolve().parents[0] / "data" / "staged"))
ANALYSIS_DIR = Path(os.getenv("ANALYSIS_DIR", Path(__file__).resolve().parents[0] / "data" / "analysis"))
ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

CSV_PATH = STAGED_DIR / "air_quality_transformed.csv"


# --------------------------------------------------------
# Load Data
# --------------------------------------------------------
def load_data():
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"❌ Missing transformed CSV at {CSV_PATH}")

    df = pd.read_csv(CSV_PATH)
    df["time"] = pd.to_datetime(df["time"], errors="coerce")
    return df


# --------------------------------------------------------
# City Summary Statistics
# --------------------------------------------------------
def city_statistics(df: pd.DataFrame):
    pollutant_cols = [
        "pm10", "pm2_5", "carbon_monoxide",
        "nitrogen_dioxide", "sulphur_dioxide",
        "ozone", "uv_index"
    ]

    summary = df.groupby("city")[pollutant_cols].agg(["mean", "max", "min"])
    summary.to_csv(ANALYSIS_DIR / "city_summary.csv")
    print("📄 Saved city summary → city_summary.csv")

    return summary


# --------------------------------------------------------
# Risk & AQI Distribution
# --------------------------------------------------------
def risk_aqi_distribution(df: pd.DataFrame):
    risk_summary = df.groupby("city")["risk_level"].value_counts().unstack(fill_value=0)
    risk_summary.to_csv(ANALYSIS_DIR / "risk_summary.csv")

    aqi_summary = df.groupby("city")["aqi_category"].value_counts().unstack(fill_value=0)
    aqi_summary.to_csv(ANALYSIS_DIR / "aqi_summary.csv")

    print("📄 Saved risk and AQI summaries")

    return risk_summary, aqi_summary


# --------------------------------------------------------
# Correlation Analysis
# --------------------------------------------------------
def correlation_matrix(df: pd.DataFrame):
    pollutant_cols = [
        "pm10", "pm2_5", "carbon_monoxide",
        "nitrogen_dioxide", "sulphur_dioxide",
        "ozone", "uv_index", "severity_score"
    ]

    corr = df[pollutant_cols].corr()
    corr.to_csv(ANALYSIS_DIR / "pollutant_correlations.csv")

    plt.figure(figsize=(10, 6))
    sns.heatmap(corr, annot=True, cmap="coolwarm")
    plt.title("Pollutant Correlation Matrix")
    plt.tight_layout()
    plt.savefig(ANALYSIS_DIR / "correlation_heatmap.png")
    plt.close()

    print("📄 Saved correlation matrix & heatmap")

    return corr


# --------------------------------------------------------
# Worst Pollution Hours (Top 10)
# --------------------------------------------------------
def worst_hours(df: pd.DataFrame):
    worst = df.sort_values("severity_score", ascending=False).head(10)
    worst.to_csv(ANALYSIS_DIR / "worst_hours.csv", index=False)
    print("📄 Saved top 10 worst hours → worst_hours.csv")

    return worst


# --------------------------------------------------------
# Time-Series Plots
# --------------------------------------------------------
def plot_time_series(df: pd.DataFrame):
    for city in df["city"].unique():
        subset = df[df["city"] == city]

        plt.figure(figsize=(12, 5))
        plt.plot(subset["time"], subset["pm2_5"], label="PM2.5")
        plt.plot(subset["time"], subset["pm10"], label="PM10")
        plt.title(f"Time Series Pollution Trend - {city}")
        plt.xlabel("Time")
        plt.ylabel("Concentration")
        plt.legend()
        plt.tight_layout()
        plt.savefig(ANALYSIS_DIR / f"time_series_{city.lower()}.png")
        plt.close()

    print("📄 Saved time-series plots for each city")


# --------------------------------------------------------
# Main Execution
# --------------------------------------------------------
def main():
    print("📥 Loading transformed data...")
    df = load_data()

    print("📊 Generating city-level statistics...")
    city_statistics(df)

    print("📈 Computing risk & AQI distributions...")
    risk_aqi_distribution(df)

    print("🔗 Correlation analysis...")
    correlation_matrix(df)

    print("🔥 Extracting worst pollution hours...")
    worst_hours(df)

    print("📉 Generating time-series plots...")
    plot_time_series(df)

    print("\n🎉 ANALYSIS COMPLETE! Files saved to /data/analysis/")


if __name__ == "__main__":
    main()
