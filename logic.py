import pandas as pd


COLUMNS = [
    "date",
    "location",
    "temp_max_c",
    "temp_min_c",
    "rain_mm",
    "humidity_pct",
    "wind_kmph",
]
NUMERIC = COLUMNS[2:]


def validate(data: pd.DataFrame) -> pd.DataFrame:
    if data is None or data.empty:
        raise ValueError("The uploaded file is empty.")

    missing = sorted(set(COLUMNS) - set(data.columns))
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))

    df = data[COLUMNS].copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    if df[COLUMNS].isna().any().any():
        raise ValueError("Missing or invalid date/readings found. Fill every required value.")
    if df["location"].astype(str).str.strip().eq("").any():
        raise ValueError("Location cannot be blank.")

    df["location"] = df["location"].astype(str).str.strip()
    if (
        df["rain_mm"].lt(0).any()
        or df["wind_kmph"].lt(0).any()
        or df["humidity_pct"].lt(0).any()
        or df["humidity_pct"].gt(100).any()
        or df["temp_min_c"].gt(df["temp_max_c"]).any()
        or df["temp_max_c"].lt(-30).any()
        or df["temp_max_c"].gt(60).any()
        or df["temp_min_c"].lt(-50).any()
        or df["rain_mm"].gt(500).any()
    ):
        raise ValueError(
            "Invalid or extreme weather range. Expected temperatures -50 to 60 C, "
            "rainfall 0 to 500 mm, humidity 0 to 100%, and non-negative wind."
        )
    if df.duplicated(["date", "location"]).any():
        raise ValueError("Duplicate location and date readings found.")
    return df.sort_values(["location", "date"]).reset_index(drop=True)


def flags(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["heavy_rain"] = out["rain_mm"] > 64.5
    out["heat"] = out["temp_max_c"] > 40
    return out


def advisories(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, row in flags(df).iterrows():
        irrigation = "Check soil moisture and reservoir level before irrigating."
        spraying = "Check wind and rainfall conditions before spraying."
        outdoor = "Review local conditions and take normal heat or rain precautions."

        if row["heavy_rain"]:
            irrigation = "Delay irrigation; inspect drainage and saturated soil first."
            spraying = "Postpone spraying because of heavy rainfall."
            outdoor = "Avoid exposed outdoor work until conditions are safer."
        if row["heat"]:
            outdoor = "Avoid strenuous peak-heat work; schedule earlier/later and plan shade and water breaks."

        rows.append(
            {
                "date": row["date"].strftime("%Y-%m-%d"),
                "location": row["location"],
                "Irrigation": irrigation,
                "Spraying": spraying,
                "Outdoor work": outdoor,
                "Heavy rainfall": bool(row["heavy_rain"]),
                "Heat": bool(row["heat"]),
            }
        )
    return pd.DataFrame(rows)


def weekly(df: pd.DataFrame) -> pd.DataFrame:
    out = flags(df).set_index("date")
    result = out.resample("W-SUN").agg(
        readings=("rain_mm", "count"),
        avg_max_c=("temp_max_c", "mean"),
        avg_min_c=("temp_min_c", "mean"),
        rain_mm=("rain_mm", "sum"),
        avg_humidity_pct=("humidity_pct", "mean"),
        avg_wind_kmph=("wind_kmph", "mean"),
        heavy_rain_days=("heavy_rain", "sum"),
        heat_days=("heat", "sum"),
    )
    return result.loc[result["readings"] > 0].round(2)
