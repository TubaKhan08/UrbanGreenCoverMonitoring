# Urban Green Cover Monitor - Complete Setup Guide

## Project Overview
This project monitors urban green cover using satellite data analysis. It consists of:
- **Backend**: Flask API with Google Earth Engine integration
- **Frontend**: HTML/CSS/JavaScript web interface

## Prerequisites Checklist

Before starting, ensure you have:
- [ ] Python 3.8 or higher installed
- [ ] Google account (for Earth Engine and Gemini API)
- [ ] Internet connection

## Step-by-Step Setup

### Step 1: Verify Python Installation

Open PowerShell and check your Python version:
```powershell
python --version
```
You should see Python 3.8 or higher. If not, install Python from https://www.python.org/

### Step 2: Navigate to Backend Directory

```powershell
cd backend
```

### Step 3: Create Virtual Environment

```powershell
python -m venv venv
```

### Step 4: Activate Virtual Environment

**For PowerShell:**
```powershell
.\venv\Scripts\Activate.ps1
```

If you get an execution policy error, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

You should see `(venv)` at the start of your prompt.

### Step 5: Install Dependencies

```powershell
pip install -r requirements.txt
```

This will install:
- Flask (web framework)
- earthengine-api (Google Earth Engine)
- geopy (geocoding)
- google-generativeai (Gemini AI)

### Step 6: Set Up Google Earth Engine

1. **Sign up for Earth Engine:**
   - Visit: https://developers.google.com/earth-engine/guides/access
   - Click "Sign Up"
   - Fill out the registration form
   - Wait for approval (usually 24-48 hours)

2. **After approval, authenticate:**
   ```powershell
   earthengine authenticate
   ```
   - This opens a browser window
   - Sign in and authorize the application
   - You'll see "Successfully saved authorization token"

### Step 7: Get Google Generative AI (Gemini) API Key

1. **Visit Google AI Studio:**
   - Go to: https://aistudio.google.com/app/apikey
   - Sign in with your Google account

2. **Create API Key:**
   - Click "Create API key"
   - Select your project or create a new one
   - Copy the API key

3. **Set Environment Variable (PowerShell):**
   ```powershell
   $env:GOOGLE_API_KEY="your-api-key-here"
   ```
   Replace `your-api-key-here` with the key you copied.

   **Note:** This is session-specific. You'll need to set it each time you open a new terminal.

### Step 8: Run the Application

```powershell
python app.py
```

You should see:
```
Google Earth Engine Initialized Successfully with default project.
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
```

### Step 9: Open in Browser

Open your web browser and go to:
```
http://127.0.0.1:5000
```

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'ee'"
**Solution:** Make sure your virtual environment is activated (you should see `(venv)` in your prompt) and run `pip install -r requirements.txt`

### Issue: "Not signed up for Earth Engine"
**Solution:** Complete the Earth Engine signup process at https://developers.google.com/earth-engine/guides/access

### Issue: "Error initializing Earth Engine: Caller does not have required permission"
**Solution:** The app now uses your default authenticated project. If you need a specific project, set:
```powershell
$env:GEE_PROJECT_ID="your-project-id"
```

### Issue: PowerShell execution policy error
**Solution:** Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` before activating the virtual environment

### Issue: API key not working
**Solution:** 
- Verify the key is set: `echo $env:GOOGLE_API_KEY`
- Make sure you copied the entire key (no spaces)
- Ensure you're using the Gemini API key from AI Studio, not a Google Cloud API key

## Project Structure

```
urban-green-cover-monitor/
├── backend/
│   ├── app.py                    # Main Flask application
│   ├── requirements.txt          # Python dependencies
│   ├── modules/
│   │   ├── regional_processor.py      # Region geometry processing
│   │   ├── multi_data_analyzer.py      # Satellite data analysis
│   │   └── regional_recommender.py    # AI recommendations
│   └── venv/                     # Virtual environment (created during setup)
└── frontend/
    ├── index.html                # Main web page
    ├── script.js                # Frontend JavaScript
    └── style.css                # Styling
```

## Next Steps After Setup

1. Test the application with a sample region (e.g., "Mumbai", "Maharashtra")
2. Enter two years for comparison (e.g., 2020 and 2023)
3. View the analysis results and AI-generated recommendations

## Support

If you encounter issues not covered here:
- Check the terminal output for error messages
- Verify all environment variables are set correctly
- Ensure Earth Engine authentication is complete


