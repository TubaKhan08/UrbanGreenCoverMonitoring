from flask import Flask, request, jsonify, send_from_directory
import ee
import os
from dotenv import load_dotenv

load_dotenv()
# --- ADD THIS HERE (GLOBAL) ---
ai_cache = {}
# Import modules from the 'modules' subdirectory
from modules.regional_processor import RegionalProcessor
from modules.multi_data_analyzer import MultiDataAnalyzer
from modules.regional_recommender import RegionalRecommender

# Initialize Flask App
app = Flask(__name__, static_folder='../frontend')


# Initialize Google Earth Engine
try:
    # IMPORTANT: Replace with your actual Google Cloud Project ID
    ee.Initialize(project='capable-respect-486413-v0')
    print("Google Earth Engine Initialized Successfully.")
except Exception as e:
    print(f"Error initializing Earth Engine: {e}")
    print("Please ensure you have authenticated and set your Project ID correctly.")



# --- API Endpoint ---
@app.route('/analyze_region', methods=['POST'])
def analyze_region_endpoint():
    """
    API endpoint to perform regional analysis based on user input.
    """
    try:
        data = request.get_json()
        if not all(k in data for k in ['state', 'district', 'year1', 'year2']):
            return jsonify({"error": "Missing required fields"}), 400

        state = data['state']
        district = data['district']
        year1 = int(data['year1'])
        year2 = int(data['year2'])

        print(f"Starting analysis for {district}, {state} between {year1} and {year2}...")

        # 1. Process the region to get its geometry and center
        processor = RegionalProcessor(state_name=state, district_name=district)
        region_geometry = processor.get_region_geometry()
        region_center = processor.get_region_center()

        if region_geometry is None:
            return jsonify({"error": f"Could not find administrative boundary for {district}, {state}"}), 404

        # 2. Analyze the multi-varied data for the two years
        analyzer = MultiDataAnalyzer(region_geometry, year1, year2)
        analysis_results = analyzer.run_analysis()
        
        # 3. Generate policy recommendations based on the analysis

        # recommender = RegionalRecommender(district, state, analysis_results['stats'], year1, year2)
        # reco_plan = recommender.generate_recommendation()

        # --- ADD CACHING HERE ---
        cache_key = f"{district}_{state}_{year1}_{year2}"

        if cache_key in ai_cache:
            print("Using cached AI response")
            reco_plan = ai_cache[cache_key]
        else:
            recommender = RegionalRecommender(district, state, analysis_results['stats'], year1, year2)
            reco_plan = recommender.generate_recommendation()
            ai_cache[cache_key] = reco_plan
        
        # Get the geometry as a GeoJSON object
        # The .getInfo() call converts the server-side ee.Geometry to a client-side dictionary
        region_geojson = region_geometry.getInfo()

        # 4. Combine all results into a final response
        final_response = {
            "center": region_center,
            "boundary": region_geojson,
            "stats": analysis_results['stats'],
            "reco_plan": reco_plan,
            "years": {"year1": year1, "year2": year2}
        }

        print(f"Analysis complete for {district}, {state}.")
        return jsonify(final_response)

    except Exception as e:
        print(f"An error occurred during analysis: {e}")
        return jsonify({"error": f"An internal server error occurred: {str(e)}"}), 500


# --- Static File Serving ---
@app.route('/')
def serve_index():
    """
    Serves the main index.html file from the frontend directory.
    """
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/<path:path>')
def serve_static_files(path):
    """
    Serves other static files like CSS and JS from the frontend directory.
    """
    return send_from_directory(app.static_folder, path)

# --- Main Execution ---
if __name__ == '__main__':
    # Use environment variable for port, default to 5000 for local development
    port = int(os.environ.get('PORT', 5000))
    # Runs the Flask app
    app.run(debug=True, port=port)