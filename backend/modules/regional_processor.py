import ee
from geopy.geocoders import Nominatim

class RegionalProcessor:
    """
    Handles the processing of administrative regions for analysis.
    This version is more robust and correctly checks for empty search results
    before attempting to process them. It also includes special handling for "Mumbai".
    """
    def __init__(self, state_name, district_name):
        self.state_name = state_name
        self.district_name = district_name
        self.district_fc = ee.FeatureCollection("FAO/GAUL/2015/level2").filter(
            ee.Filter.eq('ADM0_NAME', 'India')
        )

    def get_region_geometry(self):
        """
        Finds the geometry for the district. Handles the special case for "Mumbai"
        and uses a safe checking method for all other districts.
        """
        try:
            # --- SPECIAL HANDLING FOR MUMBAI ---
            if self.district_name.lower() == 'mumbai':
                print("Handling special case for 'Mumbai'. Combining 'Mumbai City' and 'Mumbai Suburban'.")
                mumbai_city_fc = self.district_fc.filter(ee.Filter.And(
                    ee.Filter.eq('ADM1_NAME', self.state_name),
                    ee.Filter.eq('ADM2_NAME', 'Mumbai City')
                ))
                mumbai_suburban_fc = self.district_fc.filter(ee.Filter.And(
                    ee.Filter.eq('ADM1_NAME', self.state_name),
                    ee.Filter.eq('ADM2_NAME', 'Mumbai Suburban')
                ))

                if mumbai_city_fc.size().getInfo() > 0 and mumbai_suburban_fc.size().getInfo() > 0:
                    geom_city = mumbai_city_fc.first().geometry()
                    geom_suburban = mumbai_suburban_fc.first().geometry()
                    print("Successfully found both Mumbai districts. Combining them for analysis.")
                    return geom_city.union(geom_suburban)
                else:
                    print("Error: Could not find both 'Mumbai City' and 'Mumbai Suburban' districts.")
                    return None

            # --- GENERAL, ROBUST SEARCH LOGIC FOR ALL OTHER DISTRICTS ---
            region_collection = ee.FeatureCollection([]) # Start with an empty collection

            # 1. Try for an exact match
            exact_filter = ee.Filter.And(
                ee.Filter.eq('ADM1_NAME', self.state_name),
                ee.Filter.eq('ADM2_NAME', self.district_name)
            )
            region_collection = self.district_fc.filter(exact_filter)

            # 2. If exact match fails, try a 'contains' search
            if region_collection.size().getInfo() == 0:
                print(f"Exact match for '{self.district_name}' failed. Trying fallback 'contains' search...")
                contains_filter = ee.Filter.And(
                    ee.Filter.eq('ADM1_NAME', self.state_name),
                    ee.Filter.stringContains('ADM2_NAME', self.district_name)
                )
                region_collection = self.district_fc.filter(contains_filter)

            # 3. If a region was found by either method, return its geometry
            if region_collection.size().getInfo() > 0:
                found_feature = region_collection.first()
                found_name = found_feature.get('ADM2_NAME').getInfo()
                print(f"Successfully matched input '{self.district_name}' to dataset entry '{found_name}'.")
                return found_feature.geometry()

            # 4. Fallback to Geographic Coordinates (Geopy) with Buffer
            print(f"Failed to find exact matching boundary for '{self.district_name}'.")
            print("Using Geopy fallback to create a 15km buffered point region...")
            geolocator = Nominatim(user_agent="regional_analyzer")
            location = geolocator.geocode(f"{self.district_name}, {self.state_name}, India")
            
            if location:
                # Create a 15km (15000 meters) buffer around the point
                point = ee.Geometry.Point([location.longitude, location.latitude])
                return point.buffer(15000)

            print(f"Geopy fallback also failed for '{self.district_name}'.")
            return None

        except Exception as e:
            print(f"An exception occurred in get_region_geometry for {self.district_name}, {self.state_name}: {e}")
            return None

    def get_region_center(self):
        """Gets the geographic center of the district for map focusing."""
        try:
            geometry = self.get_region_geometry()
            if geometry:
                # Use maxError=1 to ensure the centroid calculation is robust
                centroid = geometry.centroid(maxError=1).coordinates().getInfo()
                return {'lon': centroid[0], 'lat': centroid[1]}
            
            print("Warning: GEE geometry not found. Using Geopy fallback for centering.")
            geolocator = Nominatim(user_agent="regional_analyzer")
            location = geolocator.geocode(f"{self.district_name}, {self.state_name}, India")
            if location:
                return {'lat': location.latitude, 'lon': location.longitude}
            
            location_state = geolocator.geocode(f"{self.state_name}, India")
            if location_state:
                return {'lat': location_state.latitude, 'lon': location_state.longitude}

        except Exception as e:
            print(f"Error getting region center: {e}")
            # Default to a central point in India if all else fails
            return {'lat': 20.5937, 'lon': 78.9629}

