# AI-Powered Urban Green Cover Monitoring System

Compare how vegetation, surface water, built-up land, and other environmental indicators change across an Indian district between two selected years. The dashboard combines satellite analysis in Google Earth Engine with an interactive district map, comparison charts, and Gemini-generated policy suggestions.

## What the dashboard shows

| Indicator | Data source | Comparison |
| --- | --- | --- |
| Vegetation, surface water, and built-up land | Landsat 8 | Area in hectares estimated with NDVI, NDWI, and NDBI thresholds |
| Daytime land surface temperature | MODIS MOD11A1 | Mean temperature and change in °C |
| Gross primary productivity (GPP) | MODIS MOD17A2H | Photosynthetic carbon uptake indicator |
| Tropospheric nitrogen dioxide (NO₂) | Sentinel-5P | Average column density and change |
| Precipitation | CHIRPS | Rainfall totals and change in millimeters |
| Land use and land cover | MODIS MCD12Q1 | Forest, cropland, urban, and water area in hectares |

Flask serves the dashboard and handles `POST /analyze_region`. The backend resolves district boundaries using FAO GAUL, calculates year-by-year statistics in Earth Engine, and sends those statistics to Gemini for policy suggestions. The browser renders the district boundary with Leaflet and the comparisons with Chart.js.

## Run locally

You'll need Python, a Google Cloud project with Earth Engine access, and a Gemini API key from Google AI Studio for policy suggestions.

1. Clone the repository and install the backend dependencies. These commands use PowerShell.

   ```powershell
   git clone https://github.com/TubaKhan08/UrbanGreenCoverMonitoring.git
   cd UrbanGreenCoverMonitoring/backend
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\earthengine.exe authenticate
   ```

2. In [`backend/app.py`](backend/app.py), replace the project ID in `ee.Initialize(project=...)` with your Earth Engine-enabled Google Cloud project ID.

3. Create `backend/.env` with the following setting. Replace the placeholder with your own key and keep the file local.

   ```dotenv
   GOOGLE_AI_API_KEY=your_gemini_api_key
   ```

4. Start Flask from the `backend` directory.

   ```powershell
   .\.venv\Scripts\python.exe app.py
   ```

5. Open [the local dashboard](http://127.0.0.1:5000). Try **Maharashtra**, **Nashik**, and **2020–2024**, then select **Identify Changes**.

## Repository layout

| Path | Purpose |
| --- | --- |
| [`backend/app.py`](backend/app.py) | Flask entry point and analysis endpoint |
| [`backend/modules/`](backend/modules/) | Boundary lookup, satellite analysis, Gemini recommendations, and validation script |
| [`frontend/`](frontend/) | Dashboard HTML, CSS, and JavaScript |

## Research context

The project report describes case studies in Nashik, Pune, and Thane, Maharashtra, over 2018–2025. Available comparisons depend on each dataset's coverage and resolution. The dashboard reports district-level estimates, and the generated policy suggestions should be reviewed against local evidence before use in planning.

**Report authors** — Prof. S. S. Banne, Shreyas Waral, Tuba Khan, Krish Kava, and Pranjal Tathe.

## Working User Interface

![Urban Green Cover Monitor working dashboard](assets/working-ui.jpg)
