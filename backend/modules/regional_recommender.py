import os
import google.generativeai as genai

class RegionalRecommender:
    def __init__(self, district, state, stats, year1, year2):
        self.district = district
        self.state = state
        self.stats = stats
        self.year1 = year1
        self.year2 = year2

        try:
            api_keyy = os.environ["GOOGLE_AI_API_KEY"]
            genai.configure(api_key=api_keyy)
        except KeyError:
            raise ValueError("API Key for Google Generative AI not found.")
        except Exception as e:
            raise

        generation_config = {"temperature": 0.7, "top_p": 1, "top_k": 1, "max_output_tokens": 4096}
        safety_settings = [
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
        ]
        self.model = genai.GenerativeModel(
           model_name="gemini-2.5-flash",
            generation_config=generation_config,
            safety_settings=safety_settings
        )

    def _format_change(self, value, unit="hectares"):
        """Formats a numeric change value into a human-readable string."""
        if value > 1:
            return f"an increase of {abs(value):.1f} {unit}"
        elif value < -1:
            return f"a decrease of {abs(value):.1f} {unit}"
        return f"no significant change ({value:.1f} {unit})"

    def _format_stat(self, value, unit, precision=1):
        """Formats a simple statistic value."""
        return f"{value:.{precision}f} {unit}"
    
    def _build_prompt(self):
        """Constructs a detailed prompt for the Generative AI model."""
        
        # Format main stats
        veg_change_str = self._format_change(self.stats['vegetation']['change_hectares'])
        water_change_str = self._format_change(self.stats['water']['change_hectares'])
        urban_change_str = self._format_change(self.stats['built_up']['change_hectares'])

        # Format new environmental stats
        lst_change_str = self._format_change(self.stats['lst']['change'], "°C")
        gpp_change_str = self._format_change(self.stats['gpp']['change'], "kg C/m² (total)")
        no2_change_str = self._format_change(self.stats['no2']['change'], "mol/m² (avg)")
        precip_change_str = self._format_change(self.stats['precipitation']['change'], "mm (total)")

        # LULC stats
        lulc_summary_list = []
        for class_name, data in self.stats.get('lulc', {}).items():
            change = data['area2_ha'] - data['area1_ha']
            lulc_summary_list.append(f"{class_name}: {self._format_change(change, 'ha')}")
        lulc_summary = "\n        * ".join(lulc_summary_list)

        prompt = f"""
        Act as a senior environmental policy advisor for the {self.district} district, {self.state}, India.
        You must generate a concise, precise, and actionable recommendation plan based on the following satellite data.
        The tone must be professional and official.

        **Analysis Period:** {self.year1} to {self.year2}

        **Satellite Data Analysis Summary:**
        
        **1. Land Cover & Land Use (LULC) Changes:**
        * **Urban (Built-up) Area:** {urban_change_str}.
        * **Vegetation Cover (NDVI):** {veg_change_str}.
        * **Surface Water (NDWI):** {water_change_str}.
        * **Detailed LULC Changes (Hectares):**
          * {lulc_summary}
        
        **2. Environmental & Climate Indicators:**
        * **Avg. Land Surface Temp (LST):** {lst_change_str}. (Year {self.year1}: {self.stats['lst']['stat1']:.1f}°C | Year {self.year2}: {self.stats['lst']['stat2']:.1f}°C)
        * **Total Carbon Absorption (GPP):** {gpp_change_str}. (Year {self.year1}: {self.stats['gpp']['stat1']:.0f} kg C/m² | Year {self.year2}: {self.stats['gpp']['stat2']:.0f} kg C/m²)
        * **Avg. Air Pollution (NO2):** {no2_change_str}. (Year {self.year1}: {self.stats['no2']['stat1']:.2e} mol/m² | Year {self.year2}: {self.stats['no2']['stat2']:.2e} mol/m²)
        * **Total Precipitation:** {precip_change_str}. (Year {self.year1}: {self.stats['precipitation']['stat1']:.0f} mm | Year {self.year2}: {self.stats['precipitation']['stat2']:.0f} mm)

        **Your Task:**
        Generate a report in the following strict Markdown format. Do NOT include an executive summary. Start directly with the first heading.

        ### Immediate Overview
        * (Provide 3-4 concise, single-sentence bullet points summarizing the most critical data findings. e.g., "* Urban expansion has led to a significant loss of vegetation.")

        ### Actionable Recommendations
        * (Provide 3-5 detailed, multi-sentence bullet points. Each bullet should propose a specific, actionable policy or project to address the problems identified in the data. e.g., "* **Implement Greenbelt Corridors:** Mandate the creation of green corridors... This will help mitigate the Urban Heat Island effect...")

        ### Regional Planting Suggestions ({self.district} District, {self.state})
        * (Based on your expert knowledge of the **{self.district} district's specific ecology**, list 3-4 specific native or well-suited trees/plants.
        * **For each, provide a concise, 1-2 sentence justification.**
        * **Crucially, you must still link your justification directly to the data trends observed above** (e.g., LST increase, NO2 increase, water decrease).

        * **Example Format:**
        * **[Plant Name (Scientific Name)]:** A 1-2 sentence justification linking its benefit to a data point.
        * **Example:**
        * **Neem (Azadirachta indica):** Highly drought-tolerant, which is critical given the {precip_change_str}. It is also excellent for air purification, addressing NO2 levels.
        * **[Plant 2 (Scientific Name)]:** ...
        * **[Plant 3 (Scientific Name)]:** ...
        """
        return prompt.strip()

    def generate_recommendation(self):
        prompt = self._build_prompt()
        print("\n--- Sending Prompt to Generative AI ---")
        # print(prompt) # Uncomment for debugging
        print("---------------------------------------\n")
        try:
            response = self.model.generate_content(prompt)
            # Return the raw Markdown text. 
            # The frontend will be responsible for parsing it into HTML.
            return response.text
        except Exception as e:
            print(f"Error calling Generative AI: {e}")
            return (
                "**Error: Could not generate AI recommendation.**\n\n"
                f"An error occurred: {str(e)}\n\n"
                "**Raw Data Summary (for debugging):**\n"
                f"- Vegetation: {self._format_change(self.stats['vegetation']['change_hectares'])}\n"
                f"- LST Change: {self._format_change(self.stats['lst']['change'], '°C')}\n"
                f"- NO2 Change: {self._format_change(self.stats['no2']['change'], 'mol/m²')}"
            )