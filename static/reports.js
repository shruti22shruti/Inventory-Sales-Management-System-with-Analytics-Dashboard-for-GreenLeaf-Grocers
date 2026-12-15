let currentMetric = 'revenue'; // 'revenue' or 'quantity'
const data = window.ANALYTICS_DATA || {};

function setChartMetric(metric) {
  currentMetric = metric;
  document.getElementById('metricRevenueBtn').classList.toggle('active', metric === 'revenue');
  document.getElementById('metricQtyBtn').classList.toggle('active', metric === 'quantity');

  const label = metric === 'revenue' ? 'Revenue (₹)' : 'Quantity (Units)';
  ['forecastMetricBadge', 'monthlyMetricBadge', 'topProdMetricBadge', 'categoryMetricBadge'].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.textContent = label;
  });

  renderAllCharts();
}

function renderAllCharts() {
  if (typeof Plotly === 'undefined') return;
  const isRev = currentMetric === 'revenue';
  const commonLayout = {
    margin: { t: 18, r: 18, b: 42, l: 55 },
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    font: { family: 'Inter, sans-serif', size: 11, color: '#374151' },
  };

  // 1. Daily Sales + 7-Day Forecast
  const forecast = data.forecast_7d || [];
  const actuals = forecast.filter((d) => d.type === 'actual');
  const projected = forecast.filter((d) => d.type === 'forecast');

  // Connect forecast line smoothly from last actual point
  const forecastLine = actuals.length ? [actuals[actuals.length - 1], ...projected] : projected;

  Plotly.newPlot(
    'dailyForecastChart',
    [
      {
        x: actuals.map((d) => d.date),
        y: actuals.map((d) => (isRev ? d.revenue : d.units)),
        type: 'scatter',
        mode: 'lines+markers',
        name: 'Actual (14d)',
        line: { color: '#15803d', width: 2.5 },
        marker: { size: 5 },
      },
      {
        x: forecastLine.map((d) => d.date),
        y: forecastLine.map((d) => (isRev ? d.revenue : d.units)),
        type: 'scatter',
        mode: 'lines+markers',
        name: '7-Day Forecast',
        line: { color: '#d97706', width: 2.5, dash: 'dash' },
        marker: { size: 5 },
      },
    ],
    {
      ...commonLayout,
      yaxis: { title: isRev ? 'Revenue (₹)' : 'Units Sold', gridcolor: '#e5e7eb' },
      xaxis: { gridcolor: '#f3f4f6' },
      legend: { orientation: 'h', y: 1.12 },
    },
    { responsive: true, displayModeBar: false }
  );

  // 2. Monthly Sales Trend
  const monthly = data.monthly_sales || [];
  Plotly.newPlot(
    'monthlySalesChart',
    [
      {
        x: monthly.map((m) => m.month),
        y: monthly.map((m) => (isRev ? m.revenue : m.units_sold)),
        type: 'bar',
        marker: { color: '#16a34a', borderRadius: 4 },
      },
    ],
    {
      ...commonLayout,
      yaxis: { title: isRev ? 'Revenue (₹)' : 'Units Sold', gridcolor: '#e5e7eb' },
      xaxis: { type: 'category' },
    },
    { responsive: true, displayModeBar: false }
  );

  // 3. Top 10 Products (Horizontal Bar)
  const topProds = [...(data.top_products || [])].reverse();
  Plotly.newPlot(
    'topProductsChart',
    [
      {
        y: topProds.map((p) => (p.name.length > 26 ? p.name.slice(0, 24) + '...' : p.name)),
        x: topProds.map((p) => (isRev ? p.revenue : p.quantity_sold)),
        type: 'bar',
        orientation: 'h',
        marker: { color: '#0f3d24' },
      },
    ],
    {
      ...commonLayout,
      margin: { t: 15, r: 20, b: 38, l: 155 },
      xaxis: { title: isRev ? 'Revenue (₹)' : 'Quantity Sold', gridcolor: '#e5e7eb' },
    },
    { responsive: true, displayModeBar: false }
  );

  // 4. Category Share Donut
  const cats = data.category_share || [];
  Plotly.newPlot(
    'categoryShareChart',
    [
      {
        labels: cats.map((c) => c.category),
        values: cats.map((c) => (isRev ? c.revenue : c.quantity_sold)),
        type: 'pie',
        hole: 0.45,
        marker: {
          colors: ['#15803d', '#22c55e', '#0d9488', '#f59e0b', '#3b82f6', '#8b5cf6', '#ef4444'],
        },
        textinfo: 'label+percent',
      },
    ],
    {
      ...commonLayout,
      margin: { t: 15, r: 15, b: 15, l: 15 },
      showlegend: false,
    },
    { responsive: true, displayModeBar: false }
  );
}

function switchReportTab(tabName, btn) {
  document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
  document.querySelectorAll('.tab-pane').forEach((p) => p.classList.remove('active'));
  if (btn) btn.classList.add('active');
  const pane = document.getElementById('tab-' + tabName);
  if (pane) pane.classList.add('active');
}

function applyQuickRange(days) {
  const end = new Date();
  const start = new Date();
  start.setDate(end.getDate() - days);
  document.getElementById('start_date').value = start.toISOString().slice(0, 10);
  document.getElementById('end_date').value = end.toISOString().slice(0, 10);
  document.getElementById('start_date').form.submit();
}

async function triggerLowStockEmail() {
  const banner = document.getElementById('emailAlertBanner');
  banner.style.display = 'block';
  banner.innerHTML = '<div class="alert alert-info">Generating low-stock alert digest...</div>';
  try {
    const res = await fetch('/reports/send-low-stock-email', { method: 'POST' });
    const result = await res.json();
    const cls = result.mode === 'error' ? 'danger' : result.sent ? 'success' : 'info';
    let extra = '';
    if (result.preview) {
      extra = `<pre style="margin:0.5rem 0 0; white-space:pre-wrap; font-size:0.78rem;">${result.preview}</pre>`;
    }
    banner.innerHTML = `<div class="alert alert-${cls}"><strong>${result.message}</strong>${extra}</div>`;
  } catch (err) {
    banner.innerHTML = '<div class="alert alert-danger">Failed to trigger low-stock alert.</div>';
  }
}

document.addEventListener('DOMContentLoaded', () => {
  renderAllCharts();
  if (window.location.hash === '#expiry') {
    const expiryBtn = document.getElementById('expiryTabBtn');
    switchReportTab('expiry', expiryBtn);
  }
});
