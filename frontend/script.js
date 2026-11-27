// Keep track of chart instances
let vegetationChart, waterChart, urbanChart;
let lstChart, gppChart, no2Chart, precipitationChart;

// --- Theme Toggle Logic ---
const themeToggleBtn = document.getElementById('theme-toggle');
const htmlEl = document.documentElement;
let isDarkMode = htmlEl.classList.contains('dark');

function applyThemeSettings() {
    isDarkMode = htmlEl.classList.contains('dark');
    // Global Chart.js text/grid color defaults based on theme
    Chart.defaults.color = isDarkMode ? '#cbd5e1' : '#475569';
    if(Chart.defaults.scale) {
        Chart.defaults.scale.grid.color = isDarkMode ? 'rgba(255, 255, 255, 0.1)' : 'rgba(0, 0, 0, 0.1)';
    }

    // Force redraw existing charts
    [vegetationChart, waterChart, urbanChart, lstChart, gppChart, no2Chart, precipitationChart].forEach(chart => {
        if (chart) chart.update();
    });
}

themeToggleBtn.addEventListener('click', () => {
    htmlEl.classList.toggle('dark');
    applyThemeSettings();
});
applyThemeSettings();


const map = L.map('map').setView([20.5937, 78.9629], 5); // Default to India
L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', { maxZoom: 19, attribution: '© CARTO' }).addTo(map);
let geeLayerGroup = L.layerGroup().addTo(map);

const analyzeBtn = document.getElementById('analyze-btn');
const stateInput = document.getElementById('state-input');
const districtInput = document.getElementById('district-input');
const year1Input = document.getElementById('year1-input');
const year2Input = document.getElementById('year2-input');
const resultsGrid = document.getElementById('results-grid');
const recoContainer = document.getElementById('reco-container');
const loadingOverlay = document.getElementById('loading-overlay');
const resultsPlaceholder = document.getElementById('results-placeholder');

analyzeBtn.addEventListener('click', handleAnalysis);

// --- INTERACTIVE MAP CLICK (Reverse Geocoding) ---
map.on('click', async function(e) {
    const lat = e.latlng.lat;
    const lng = e.latlng.lng;
    
    try {
        const response = await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}&addressdetails=1`);
        const data = await response.json();
        
        if (data && data.address) {
            const state = data.address.state || '';
            const districtRaw = data.address.state_district || data.address.county || data.address.city || '';
            
            if (state && districtRaw) {
                const cleanDistrict = districtRaw.replace(/ District$/i, '').replace(/ district$/i, '').trim();
                stateInput.value = state;
                districtInput.value = cleanDistrict;
            }
        }
    } catch (error) {
        console.error("Reverse geocoding failed:", error);
    }
});



async function handleAnalysis() {
    const state = stateInput.value.trim();
    const district = districtInput.value.trim();
    const year1 = year1Input.value;
    const year2 = year2Input.value;

    if (!state || !district || !year1 || !year2) {
        recoContainer.innerHTML = `<div class="flex items-center justify-center h-full"><p class="text-rose-500 font-medium">Error: Please fill in all fields.</p></div>`;
        return;
    }

    setLoading(true);
    resetUI();

    try {
        const response = await fetch('/analyze_region', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ state, district, year1, year2 })
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Backend analysis failed.');
        }
        const data = await response.json();
        updateDashboard(data);
    } catch (error) {
        console.error("Analysis failed:", error);
        recoContainer.innerHTML = `<div class="flex items-center text-rose-500 h-full p-4"><b>Error:</b> ${error.message}</div>`;
        resultsPlaceholder.classList.remove('hidden');
        resultsGrid.classList.add('hidden');
    } finally {
        setLoading(false);
    }
}

function setLoading(isLoading) {
    loadingOverlay.classList.toggle('hidden', !isLoading);
    analyzeBtn.disabled = isLoading;
    if (isLoading) analyzeBtn.innerHTML = 'Analyzing...';
    else analyzeBtn.innerHTML = 'Identify Changes';
}

function resetUI() {
    // Hide grid and show placeholder
    resultsGrid.classList.remove('grid');
    resultsGrid.classList.add('hidden');
    resultsPlaceholder.classList.remove('hidden');

    // Reset charts layout inside grid
    const chartCards = document.querySelectorAll('.chart-card');
    chartCards.forEach(card => card.classList.add('hidden'));

    recoContainer.innerHTML = `<div class="flex items-center justify-center h-full"><p class="text-slate-400 dark:text-slate-500 text-center italic">Analysis required to uncover AI-driven insights.</p></div>`;
    geeLayerGroup.clearLayers();
}

function createBarChart(canvasId, label, year1, year2, data1, data2, color1, color2) {
    const ctx = document.getElementById(canvasId).getContext('2d');
    
    // Set text colors dynamically based on dark mode state
    const textColor = isDarkMode ? '#cbd5e1' : '#475569';
    const gridColor = isDarkMode ? 'rgba(255,255,255,0.1)' : 'rgba(0,0,0,0.1)';

    return new Chart(ctx, {
        type: 'bar',
        data: {
            labels: [year1, year2],
            datasets: [{
                label: label,
                data: [data1, data2],
                backgroundColor: [color1, color2],
                borderColor: [color1, color2],
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            color: textColor,
            scales: { 
                y: { 
                    beginAtZero: true,
                    grid: { color: gridColor },
                    ticks: {
                        color: textColor,
                        callback: function(value) {
                            if (value >= 1e6 || value <= -1e6) return value / 1e6 + 'M';
                            else if (value >= 1e3 || value <= -1e3) return value / 1e3 + 'k';
                            return value;
                        }
                    }
                },
                x: {
                    grid: { display: false },
                    ticks: { color: textColor }
                }
            },
            plugins: { 
                legend: { display: false },
                tooltip: {
                    backgroundColor: isDarkMode ? 'rgba(15, 23, 42, 0.9)' : 'rgba(255, 255, 255, 0.9)',
                    titleColor: isDarkMode ? '#fff' : '#000',
                    bodyColor: isDarkMode ? '#cbd5e1' : '#475569',
                    borderColor: isDarkMode ? '#334155' : '#cbd5e1',
                    borderWidth: 1,
                    callbacks: {
                        label: function(context) {
                            return context.dataset.label + ': ' + context.parsed.y.toLocaleString();
                        }
                    }
                }
            }
        }
    });
}


function updateDashboard(data) {
    // Center map and draw boundary
    map.setView([data.center.lat, data.center.lon], 9);
    geeLayerGroup.clearLayers();
    const boundaryLayer = L.geoJSON(data.boundary, {
        style: { color: "#06b6d4", weight: 3, fillOpacity: 0.1 }
    });
    geeLayerGroup.addLayer(boundaryLayer);
    map.fitBounds(boundaryLayer.getBounds());
    setTimeout(() => map.invalidateSize(), 100);

    resultsPlaceholder.classList.add('hidden');
    resultsGrid.classList.remove('hidden');
    resultsGrid.classList.add('grid');

    const chartCards = document.querySelectorAll('.chart-card');
    chartCards.forEach(card => card.classList.remove('hidden'));

    // --- AI Recommendation ---
    const reco_html = marked.parse(data.reco_plan);
    recoContainer.innerHTML = reco_html;

    // Destroy old charts
    if (vegetationChart) vegetationChart.destroy();
    if (waterChart) waterChart.destroy();
    if (urbanChart) urbanChart.destroy();
    if (lstChart) lstChart.destroy();
    if (gppChart) gppChart.destroy();
    if (no2Chart) no2Chart.destroy();
    if (precipitationChart) precipitationChart.destroy();
    
    const y1 = data.years.year1;
    const y2 = data.years.year2;

    // --- Update LULC Stats ---
    const lulcContainer = document.getElementById('lulc-stats-container');
    const lulcData = data.stats.lulc;
    let lulcHtml = '';

    if (lulcData && Object.keys(lulcData).length > 0) {
        for (const className in lulcData) {
            const change = lulcData[className].area2_ha - lulcData[className].area1_ha;
            let changeStr = '';
            if (change > 1) {
                changeStr = `(<span class="text-emerald-500 font-bold">+${change.toFixed(0)}</span>)`;
            } else if (change < -1) {
                changeStr = `(<span class="text-rose-500 font-bold">${change.toFixed(0)}</span>)`;
            } else {
                changeStr = `(<span class="text-slate-400">~0</span>)`;
            }

            lulcHtml += `
                <div class="flex flex-col bg-white dark:bg-slate-800 p-3 rounded-lg border border-slate-100 dark:border-slate-700">
                    <span class="font-medium text-slate-500 dark:text-slate-400 text-xs uppercase mb-1">${className}</span>
                    <div class="flex items-baseline justify-between">
                        <span class="text-lg font-bold text-slate-800 dark:text-slate-100">${lulcData[className].area2_ha.toLocaleString('en-US', { maximumFractionDigits: 0 })} ha</span>
                        <span class="text-xs">${changeStr}</span>
                    </div>
                </div>
            `;
        }
    } else {
        lulcHtml = '<p class="text-slate-500">LULC data not available.</p>';
    }
    lulcContainer.innerHTML = lulcHtml;

    // Update Titles inside Chart Cards
    document.querySelector('.metric-vegetation .chart-title').innerHTML = `Vegetation: <span class="bg-emerald-100 dark:bg-emerald-900/30 text-emerald-700 dark:text-emerald-400 px-2 py-0.5 rounded text-xs ml-1">${data.stats.vegetation.change_hectares > 0 ? '+' : ''}${data.stats.vegetation.change_hectares.toFixed(0)} ha</span>`;
    document.querySelector('.metric-water .chart-title').innerHTML = `Surface Water: <span class="bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400 px-2 py-0.5 rounded text-xs ml-1">${data.stats.water.change_hectares > 0 ? '+' : ''}${data.stats.water.change_hectares.toFixed(0)} ha</span>`;
    document.querySelector('.metric-urban .chart-title').innerHTML = `Urban: <span class="bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-300 px-2 py-0.5 rounded text-xs ml-1">${data.stats.built_up.change_hectares > 0 ? '+' : ''}${data.stats.built_up.change_hectares.toFixed(0)} ha</span>`;
    document.querySelector('.metric-lst .chart-title').innerHTML = `Avg LST: <span class="bg-orange-100 dark:bg-orange-900/30 text-orange-700 dark:text-orange-400 px-2 py-0.5 rounded text-xs ml-1">${data.stats.lst.change > 0 ? '+' : ''}${data.stats.lst.change.toFixed(2)} °C</span>`;
    document.querySelector('.metric-gpp .chart-title').innerHTML = `Carbon (GPP): <span class="bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 px-2 py-0.5 rounded text-xs ml-1">${data.stats.gpp.change > 0 ? '+' : ''}${data.stats.gpp.change.toFixed(0)} kg</span>`;
    document.querySelector('.metric-precipitation .chart-title').innerHTML = `Precipitation: <span class="bg-cyan-100 dark:bg-cyan-900/30 text-cyan-700 dark:text-cyan-400 px-2 py-0.5 rounded text-xs ml-1">${data.stats.precipitation.change > 0 ? '+' : ''}${data.stats.precipitation.change.toFixed(0)} mm</span>`;

    // Neon Accent Colors
    vegetationChart = createBarChart('vegetation-chart', 'Vegetation (Hectares)', y1, y2, data.stats.vegetation.area1_ha, data.stats.vegetation.area2_ha, '#10b981', '#34d399');
    waterChart = createBarChart('water-chart', 'Water (Hectares)', y1, y2, data.stats.water.area1_ha, data.stats.water.area2_ha, '#3b82f6', '#60a5fa');
    urbanChart = createBarChart('urban-chart', 'Urban (Hectares)', y1, y2, data.stats.built_up.area1_ha, data.stats.built_up.area2_ha, '#64748b', '#94a3b8');
    lstChart = createBarChart('lst-chart', 'Avg. LST (°C)', y1, y2, data.stats.lst.stat1, data.stats.lst.stat2, '#f97316', '#fdba74');
    gppChart = createBarChart('gpp-chart', 'Total GPP (kg C/m²)', y1, y2, data.stats.gpp.stat1, data.stats.gpp.stat2, '#059669', '#34d399');
    no2Chart = createBarChart('no2-chart', 'Avg. NO2 (mol/m²)', y1, y2, data.stats.no2.stat1, data.stats.no2.stat2, '#8b5cf6', '#a78bfa');
    precipitationChart = createBarChart('precipitation-chart', 'Total Precipitation (mm)', y1, y2, data.stats.precipitation.stat1, data.stats.precipitation.stat2, '#06b6d4', '#67e8f9');
}