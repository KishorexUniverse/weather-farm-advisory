import html
import json
import os
import re
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

from logic import advisories, flags, validate, weekly


load_dotenv()
ROOT = Path(__file__).parent
SAMPLE_PATH = ROOT / "data" / "weather_daily.csv"

st.set_page_config(
    page_title="Weather Report & Farm Advisory",
    page_icon="🌦️",
    layout="wide",
)


def groq_key():
    try:
        secret_key = st.secrets.get("GROQ_API_KEY")
    except Exception:
        secret_key = None
    return secret_key or os.getenv("GROQ_API_KEY")


def ask_groq(prompt_name: str, payload: dict):
    key = groq_key()
    if not key:
        raise ValueError("GROQ_API_KEY is not configured.")

    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    prompt = (ROOT / "prompts" / prompt_name).read_text(encoding="utf-8")
    response = Groq(api_key=key).chat.completions.create(
        model=model,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps(payload, default=str)},
        ],
    )
    return json.loads(response.choices[0].message.content)


def selected_iso_dates(df: pd.DataFrame):
    return set(df["date"].dt.strftime("%Y-%m-%d"))


def validate_summary_dates(text: str, allowed_dates: set[str]) -> bool:
    mentioned = set(re.findall(r"\b\d{4}-\d{2}-\d{2}\b", text))
    return mentioned.issubset(allowed_dates)


st.html(
    """
    <style>
      .weather-header {
        background: linear-gradient(115deg, #087f5b 0%, #20c997 48%, #45b8d8 100%);
        color: white;
        border-radius: 22px;
        padding: 28px 34px;
        margin: 0 0 24px 0;
        box-shadow: 0 14px 35px rgba(23, 78, 63, .18);
      }
      .weather-header h1 { margin: 0; color: white; font-size: clamp(28px, 4vw, 46px); }
      .weather-header p { margin: 8px 0 14px; color: #effff8; font-size: 17px; }
      .historical-badge {
        display: inline-block; background: rgba(255,255,255,.92); color: #087f5b;
        border-radius: 999px; padding: 6px 12px; font-weight: 700; font-size: 13px;
      }
      .metric-grid { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 16px; margin-bottom: 22px; }
      .metric-card {
        min-height: 118px; border-radius: 18px; padding: 18px 20px; color: #fff;
        box-shadow: 0 8px 22px rgba(30, 50, 45, .12); overflow: hidden;
      }
      .metric-card .label { font-size: 14px; opacity: .92; font-weight: 600; }
      .metric-card .value { font-size: 31px; font-weight: 800; margin-top: 8px; }
      .metric-card .icon { float: right; font-size: 28px; opacity: .9; }
      .metric-orange { background: linear-gradient(135deg,#fb923c,#f97316); }
      .metric-blue { background: linear-gradient(135deg,#38bdf8,#2563eb); }
      .metric-teal { background: linear-gradient(135deg,#2dd4bf,#0f766e); }
      .metric-purple { background: linear-gradient(135deg,#a78bfa,#7c3aed); }
      .metric-red { background: linear-gradient(135deg,#fb7185,#dc2626); }
      .metric-yellow { background: linear-gradient(135deg,#fde68a,#f59e0b); color:#573800; }
      .section-title { font-size: 22px; color:#174c3c; margin: 18px 0 10px; font-weight:800; }
      .advisory-grid { display:grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap:14px; margin-bottom:18px; }
      .advisory-card { background:white; border-radius:16px; padding:16px; box-shadow:0 6px 18px rgba(27,63,51,.10); border-top:5px solid #ccc; }
      .advisory-card.green { border-top-color:#22c55e; }
      .advisory-card.blue { border-top-color:#38bdf8; }
      .advisory-card.orange { border-top-color:#fb923c; }
      .advisory-card h4 { margin:0 0 8px; color:#25463b; }
      .advisory-card p { margin:0; line-height:1.45; color:#455f57; }
      .advisory-date { color:#087f5b; font-weight:800; margin-bottom:8px; }
      .ai-panel { background:white; border-radius:18px; padding:20px; box-shadow:0 8px 24px rgba(27,63,51,.10); }
      .block-container { padding-top: 1.5rem; }
      [data-testid="stSidebar"] { background:#eff9f3; }
      @media (max-width: 900px) {
        .metric-grid { grid-template-columns: repeat(2,minmax(0,1fr)); }
        .advisory-grid { grid-template-columns:1fr; }
      }
      @media (max-width: 560px) {
        .metric-grid { grid-template-columns:1fr; }
        .weather-header { padding:22px 20px; }
      }
    </style>
    """
)

st.html(
    """
    <div class="weather-header">
      <h1>🌦️ Weather Report &amp; Farm Advisory 🚜</h1>
      <p>Historical Weather Analytics &amp; Farm Guidance</p>
      <span class="historical-badge">● Historical Data</span>
    </div>
    """
)

with st.sidebar:
    st.header("Dashboard Controls")
    upload = st.file_uploader("CSV file uploader", type=["csv"])
    use_sample = st.checkbox("Use sample dataset", value=upload is None)

try:
    if upload is not None:
        raw = pd.read_csv(upload)
    elif use_sample:
        raw = pd.read_csv(SAMPLE_PATH)
    else:
        st.info("Upload a CSV or enable the sample dataset.")
        st.stop()
    weather = validate(raw)
except (ValueError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
    st.error(str(exc))
    st.stop()

st.markdown('<div class="section-title">Dataset preview</div>', unsafe_allow_html=True)
st.dataframe(weather, hide_index=True)

with st.sidebar:
    location = st.selectbox("Location", sorted(weather["location"].unique()))
    location_data = weather[weather["location"] == location].copy()
    first, last = location_data["date"].min().date(), location_data["date"].max().date()
    date_range = st.date_input(
        "Date range",
        value=(first, last),
        min_value=first,
        max_value=last,
    )
    language = st.selectbox(
        "Regional language",
        ["Tamil", "Hindi", "Telugu", "Kannada", "Malayalam"],
    )

if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
    st.warning("Select both a start and end date.")
    st.stop()

start_date, end_date = date_range
selected = location_data[
    (location_data["date"].dt.date >= start_date)
    & (location_data["date"].dt.date <= end_date)
].copy()

if selected.empty:
    st.warning("No readings match this location and date range.")
    st.stop()

range_days = (end_date - start_date).days + 1
available_days = selected["date"].dt.normalize().nunique()
if available_days < range_days:
    st.warning("Some dates in the selected range have no readings. Summaries use available readings only.")

if (selected["rain_mm"] > 200).any() or (selected["temp_max_c"] > 50).any():
    st.warning("Extreme readings are present. Review source quality before operational use.")

marked = flags(selected)
allowed_dates = selected_iso_dates(selected)

metrics = [
    ("metric-orange", "🌡️", "Maximum temperature", f"{selected['temp_max_c'].max():.1f} °C"),
    ("metric-blue", "🌧️", "Rainfall", f"{selected['rain_mm'].sum():.1f} mm"),
    ("metric-teal", "💧", "Humidity", f"{selected['humidity_pct'].mean():.1f} %"),
    ("metric-purple", "💨", "Wind speed", f"{selected['wind_kmph'].mean():.1f} km/h"),
    ("metric-red", "⛈️", "Heavy rain days", f"{int(marked['heavy_rain'].sum())}"),
    ("metric-yellow", "☀️", "Heat days", f"{int(marked['heat'].sum())}"),
]
cards = "".join(
    f'<div class="metric-card {css}"><span class="icon">{icon}</span>'
    f'<div class="label">{label}</div><div class="value">{value}</div></div>'
    for css, icon, label, value in metrics
)
st.html(f'<div class="metric-grid">{cards}</div>')

chart_df = selected.sort_values("date").copy()
chart_df["heavy_rain"] = chart_df["rain_mm"] > 64.5
chart_df["heat"] = chart_df["temp_max_c"] > 40
temperature_chart = (
    alt.Chart(chart_df)
    .transform_fold(["temp_max_c", "temp_min_c"], as_=["Temperature", "Value"])
    .mark_line(point=True)
    .encode(
        x=alt.X("date:T", title="Date"),
        y=alt.Y("Value:Q", title="Temperature (°C)"),
        color=alt.Color(
            "Temperature:N",
            scale=alt.Scale(domain=["temp_max_c", "temp_min_c"], range=["#F97316", "#38BDF8"]),
            legend=alt.Legend(title="Temperature"),
        ),
        tooltip=["date:T", "Temperature:N", "Value:Q"],
    )
    .properties(height=330, title="Temperature trend")
)

rain_chart = (
    alt.Chart(chart_df)
    .mark_bar()
    .encode(
        x=alt.X("date:T", title="Date"),
        y=alt.Y("rain_mm:Q", title="Rainfall (mm)"),
        color=alt.condition(
            alt.datum.rain_mm > 64.5,
            alt.value("#DC2626"),
            alt.value("#38BDF8"),
        ),
        tooltip=["date:T", "rain_mm:Q", "heavy_rain:N"],
    )
    .properties(height=330, title="Daily rainfall")
)

left, right = st.columns(2)
with left:
    st.altair_chart(temperature_chart, width="stretch")
with right:
    st.altair_chart(rain_chart, width="stretch")

st.markdown('<div class="section-title">Flagged historical observations</div>', unsafe_allow_html=True)
flagged = marked[marked["heavy_rain"] | marked["heat"]]
if flagged.empty:
    st.info("No heavy rainfall or heat days in the selected range.")
else:
    st.dataframe(
        flagged[["date", "location", "temp_max_c", "rain_mm", "heavy_rain", "heat"]],
        hide_index=True,
    )

st.markdown('<div class="section-title">Weekly summary</div>', unsafe_allow_html=True)
weeks = weekly(selected)
st.dataframe(weeks)

st.markdown('<div class="section-title">Daily farm advisory</div>', unsafe_allow_html=True)
daily = advisories(selected)
for row in daily.to_dict("records"):
    row_html = (
        f'<div class="advisory-date">{html.escape(str(row["date"]))}</div>'
        '<div class="advisory-grid">'
        f'<div class="advisory-card green"><h4>🌱 Irrigation guidance</h4><p>{html.escape(str(row["Irrigation"]))}</p></div>'
        f'<div class="advisory-card blue"><h4>💧 Spraying guidance</h4><p>{html.escape(str(row["Spraying"]))}</p></div>'
        f'<div class="advisory-card orange"><h4>☀️ Outdoor work guidance</h4><p>{html.escape(str(row["Outdoor work"]))}</p></div>'
        '</div>'
    )
    st.html(row_html)

st.markdown('<div class="section-title">AI weather assistant</div>', unsafe_allow_html=True)

summary_col, translate_col = st.columns(2)
with summary_col:
    st.markdown('<div class="ai-panel"><h3>Historical Summary</h3>', unsafe_allow_html=True)
    st.caption("Groq receives only calculated weekly values for the selected location.")
    if st.button("Generate Historical Summary", type="primary", width="stretch"):
        try:
            with st.spinner("Generating historical summary…"):
                result = ask_groq(
                    "summary.txt",
                    {
                        "location": location,
                        "start_date": min(allowed_dates),
                        "end_date": max(allowed_dates),
                        "weeks": weeks.reset_index().to_dict("records"),
                    },
                )
            summary = result.get("summary")
            if not isinstance(summary, str) or not summary.strip():
                raise ValueError("The AI response did not contain a summary.")
            if not validate_summary_dates(summary, allowed_dates):
                raise ValueError("The AI response mentioned dates outside the selected data.")
            st.success(summary)
        except Exception as exc:
            st.error(f"AI summary unavailable: {exc}")
    st.markdown("</div>", unsafe_allow_html=True)

with translate_col:
    st.markdown('<div class="ai-panel"><h3>Advisory Translation</h3>', unsafe_allow_html=True)
    st.caption(f"Translate the first seven advisory dates into {language}.")
    if st.button("Translate Advisory", type="primary", width="stretch"):
        try:
            batch = daily.head(7).to_dict("records")
            with st.spinner(f"Translating advisories to {language}…"):
                result = ask_groq(
                    "advisory.txt",
                    {"language": language, "advisories": batch},
                )
            translated = result.get("advisories")
            if not isinstance(translated, list) or len(translated) != len(batch):
                raise ValueError("The AI response has an invalid advisories array.")
            source_dates = {row["date"] for row in batch}
            if {row.get("date") for row in translated} != source_dates:
                raise ValueError("Translated dates do not match selected data.")
            if any(not isinstance(row.get("text"), str) or not row["text"].strip() for row in translated):
                raise ValueError("A translated advisory is missing.")
            if any(row["date"] not in allowed_dates for row in translated):
                raise ValueError("Translated advisories contain an out-of-range date.")
            st.caption("Review translations before field use.")
            st.dataframe(pd.DataFrame(translated), hide_index=True)
        except Exception as exc:
            st.error(f"Translation unavailable or invalid: {exc}")
    st.markdown("</div>", unsafe_allow_html=True)
