import ee

class MultiDataAnalyzer:
    """
    Performs multi-varied data analysis on a given region using GEE.
    Analyzes:
    - Vegetation (NDVI), Water (NDWI), Built-up (NDBI)
    - Land Surface Temperature (LST)
    - Gross Primary Productivity (GPP - Carbon Absorption)
    - Air Pollution (NO2)
    - Precipitation
    - Land Use/Land Cover (LULC)
    """
    def __init__(self, geometry, year1, year2):
        self.geometry = geometry
        self.year1 = year1
        self.year2 = year2
        self.scale = 1000  # Default scale for stats. LST/GPP will use native.

    # --- LANDSAT (NDVI, NDWI, NDBI) HELPERS ---

    def _get_landsat_collection(self, year):
        start_date = f'{year}-01-01'
        end_date = f'{year}-12-31'
        return (ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
                .filterBounds(self.geometry)
                .filterDate(start_date, end_date)
                .filter(ee.Filter.lt('CLOUD_COVER', 25))
                .median()
                .clip(self.geometry))

    def _calculate_index(self, image, index_type):
        if index_type == 'NDVI':
            return image.normalizedDifference(['SR_B5', 'SR_B4']).rename('NDVI')
        elif index_type == 'NDWI':
            return image.normalizedDifference(['SR_B3', 'SR_B5']).rename('NDWI')
        elif index_type == 'NDBI':
            return image.normalizedDifference(['SR_B6', 'SR_B5']).rename('NDBI')
        return None

    def _get_area_and_change(self, index_map1, index_map2, threshold):
        area1_img = index_map1.gt(threshold).multiply(ee.Image.pixelArea())
        area2_img = index_map2.gt(threshold).multiply(ee.Image.pixelArea())
        
        area1_stats = area1_img.reduceRegion(reducer=ee.Reducer.sum(), geometry=self.geometry, scale=self.scale, maxPixels=1e9)
        area2_stats = area2_img.reduceRegion(reducer=ee.Reducer.sum(), geometry=self.geometry, scale=self.scale, maxPixels=1e9)
        
        area1_ha = ee.Number(area1_stats.values().get(0)).divide(10000).getInfo()
        area2_ha = ee.Number(area2_stats.values().get(0)).divide(10000).getInfo()
        
        area1_ha = area1_ha or 0
        area2_ha = area2_ha or 0
        
        change_ha = area2_ha - area1_ha
        return {'area1_ha': area1_ha, 'area2_ha': area2_ha, 'change_hectares': change_ha}

    # --- NEW ANALYSIS METHODS ---

    def _analyze_stat_change(self, collection_name, band_name, year1, year2, reducer, scale_factor=1, unit_conversion=0):
        """
        Generic helper for mean/sum stats (LST, GPP, NO2, Precip).
        'reducer' should be ee.Reducer.mean() or ee.Reducer.sum().
        """
        try:
            collection = ee.ImageCollection(collection_name).filterBounds(self.geometry)
            
            image1 = collection.filterDate(f'{year1}-01-01', f'{year1}-12-31').select(band_name).reduce(reducer).clip(self.geometry)
            image2 = collection.filterDate(f'{year2}-01-01', f'{year2}-12-31').select(band_name).reduce(reducer).clip(self.geometry)

            # Reduce the raw images.
            stat1_dict = image1.reduceRegion(reducer=ee.Reducer.mean(), geometry=self.geometry, scale=self.scale, maxPixels=1e9)
            stat2_dict = image2.reduceRegion(reducer=ee.Reducer.mean(), geometry=self.geometry, scale=self.scale, maxPixels=1e9)

            # Use ee.Algorithms.If to check if the dictionary is empty on the server-side
            # If size > 0, get the first value. Otherwise, return 0.
            stat1_val = ee.Algorithms.If(
                stat1_dict.size().gt(0),  # Condition: dictionary is not empty
                stat1_dict.values().get(0), # True: get the first value
                0                         # False: return 0
            )
            stat2_val = ee.Algorithms.If(
                stat2_dict.size().gt(0),
                stat2_dict.values().get(0),
                0
            )

            # Now get the info
            stat1 = stat1_val.getInfo()
            stat2 = stat2_val.getInfo()

            # Handle the 'null' case (where dict was {'band': null} and get(0) returned null)
            stat1 = stat1 or 0
            stat2 = stat2 or 0
            
            # Apply scaling and unit conversion AFTER getting the numbers.
            stat1 = (stat1 * scale_factor) + unit_conversion
            stat2 = (stat2 * scale_factor) + unit_conversion

            change = stat2 - stat1
            
            return {'stat1': stat1, 'stat2': stat2, 'change': change}
        except Exception as e:
            print(f"Error analyzing {collection_name} (band: {band_name}): {e}")
            return {'stat1': 0, 'stat2': 0, 'change': 0}

    def _analyze_lulc(self):
        """
        Calculates area for key Land Use/Land Cover classes.
        Returns data formatted for a grouped bar chart.
        """
        try:
            collection = ee.ImageCollection('MODIS/061/MCD12Q1').select('LC_Type1')
            
            # --- START OF LULC FIX ---
            # Corrected class map.
            # Forest is a range (1-5), Cropland (12), Urban (13), Water (17)
            class_map = {
                'Forest': [1, 2, 3, 4, 5],
                'Cropland': [12],
                'Urban': [13],
                'Water': [17]
            }
            # --- END OF LULC FIX ---
            
            image1 = collection.filterDate(f'{self.year1}-01-01', f'{self.year1}-12-31').first().clip(self.geometry)
            image2 = collection.filterDate(f'{self.year2}-01-01', f'{self.year2}-12-31').first().clip(self.geometry)

            lulc_stats = {}
            pixel_area = ee.Image.pixelArea().divide(10000) # Hectares

            for class_name, class_values in class_map.items():
                # Use .remap() to handle multiple classes (like for Forest)
                # This creates a binary image (1 for any matching class, 0 otherwise)
                binary_img1 = image1.remap(class_values, ee.List.repeat(1, len(class_values)), 0)
                binary_img2 = image2.remap(class_values, ee.List.repeat(1, len(class_values)), 0)

                area1_img = binary_img1.multiply(pixel_area)
                area2_img = binary_img2.multiply(pixel_area)
                
                # --- START OF LULC FIX 2 ---
                # Get the value from the reducer by its band name, which is 'remapped'.
                # A safer way is to just get the first value from the dictionary.
                area1 = area1_img.reduceRegion(reducer=ee.Reducer.sum(), geometry=self.geometry, scale=500, maxPixels=1e9).values().get(0).getInfo()
                area2 = area2_img.reduceRegion(reducer=ee.Reducer.sum(), geometry=self.geometry, scale=500, maxPixels=1e9).values().get(0).getInfo()
                # --- END OF LULC FIX 2 ---

                lulc_stats[class_name] = {
                    'area1_ha': area1 or 0,
                    'area2_ha': area2 or 0
                }
            
            return lulc_stats
        except Exception as e:
            print(f"Error analyzing LULC: {e}")
            if 'first() on an empty collection' in str(e):
                print(f"Warning: LULC data may not be available for {self.year1} or {self.year2} (MCD12Q1 is often delayed).")
            return {}

    # --- MAIN WORKFLOW ---

    def run_analysis(self):
        """Executes the full analysis workflow."""
        
        # --- 1. Landsat Indices (Original Analysis) ---
        image1 = self._get_landsat_collection(self.year1)
        image2 = self._get_landsat_collection(self.year2)

        ndvi1, ndwi1, ndbi1 = [self._calculate_index(image1, i) for i in ['NDVI', 'NDWI', 'NDBI']]
        ndvi2, ndwi2, ndbi2 = [self._calculate_index(image2, i) for i in ['NDVI', 'NDWI', 'NDBI']]

        stats = {
            'vegetation': self._get_area_and_change(ndvi1, ndvi2, 0.2),
            'water': self._get_area_and_change(ndwi1, ndwi2, 0.0),
            'built_up': self._get_area_and_change(ndbi1, ndbi2, 0.0)
        }
        
        # --- 2. Land Surface Temperature (LST) ---
        stats['lst'] = self._analyze_stat_change(
            'MODIS/061/MOD11A1', 'LST_Day_1km', self.year1, self.year2,
            reducer=ee.Reducer.mean(),
            scale_factor=0.02,
            unit_conversion=-273.15
        )
        
        # --- 3. Carbon Absorption (GPP) ---
        stats['gpp'] = self._analyze_stat_change(
            'MODIS/061/MOD17A2H', 'Gpp', self.year1, self.year2,
            reducer=ee.Reducer.sum(),
            scale_factor=0.0001
        )
        
        # --- 4. Air Pollution (NO2) ---
        stats['no2'] = self._analyze_stat_change(
            'COPERNICUS/S5P/OFFL/L3_NO2', 'tropospheric_NO2_column_number_density', self.year1, self.year2,
            reducer=ee.Reducer.mean()
        )

        # --- 5. Precipitation ---
        stats['precipitation'] = self._analyze_stat_change(
            'UCSB-CHG/CHIRPS/PENTAD', 'precipitation', self.year1, self.year2,
            reducer=ee.Reducer.sum()
        )
        
        # --- 6. Land Use/Land Cover (LULC) ---
        stats['lulc'] = self._analyze_lulc()
        
        return {"stats": stats}