let dailyChart = null;
let buildingChart = null;

const palette = ["#21a780", "#5689df", "#a58ae8", "#efa45d", "#54b8c5", "#d87891"];

function numberFormat(value) {
  return Number(value).toLocaleString("en-IN", {maximumFractionDigits: 2});
}

async function loadDashboard() {
  const start = document.getElementById("startDate").value;
  const end = document.getElementById("endDate").value;
  const params = new URLSearchParams();
  if (start) params.set("start", start);
  if (end) params.set("end", end);

  try {
    const response = await fetch("/api/dashboard?" + params.toString());
    const data = await response.json();

    if (!response.ok || data.error) {
      alert(data.error || "Could not load dashboard.");
      return;
    }
    if (data.empty) {
      document.getElementById("totalEnergy").textContent = "0";
      document.getElementById("averageDaily").textContent = "0";
      document.getElementById("buildingCount").textContent = "0";
      document.getElementById("highestBuilding").textContent = "No data";
      document.getElementById("recordsBody").innerHTML = '<tr><td colspan="3">No records for this date range.</td></tr>';
      if (dailyChart) dailyChart.destroy();
      if (buildingChart) buildingChart.destroy();
      document.getElementById("buildingLegend").innerHTML = "";
      return;
    }

    document.getElementById("totalEnergy").textContent = numberFormat(data.total_energy);
    document.getElementById("averageDaily").textContent = numberFormat(data.average_daily);
    document.getElementById("buildingCount").textContent = data.building_count;
    document.getElementById("highestBuilding").textContent = data.highest_building;

    drawDailyChart(data);
    drawBuildingChart(data);
    fillRecords(data.records);

    const topValue = data.building_values[0] || 0;
    const total = data.total_energy || 1;
    const share = Math.round((topValue / total) * 100);
    document.getElementById("insightText").textContent =
      data.highest_building + " has the highest recorded consumption, accounting for about " +
      share + "% of the energy used in the selected period. Review its operating hours and equipment usage.";
  } catch (error) {
    console.error(error);
    alert("Unable to connect to the server. Make sure the Flask app is running.");
  }
}

function drawDailyChart(data) {
  const ctx = document.getElementById("dailyChart");
  if (dailyChart) dailyChart.destroy();
  dailyChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: data.date_labels,
      datasets: [{
        label: "Energy (kWh)",
        data: data.daily_values,
        borderColor: "#1ca27d",
        backgroundColor: "rgba(28,162,125,.10)",
        fill: true,
        tension: .35,
        borderWidth: 2,
        pointRadius: 3,
        pointBackgroundColor: "#1ca27d"
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {legend: {display: false}},
      scales: {
        x: {grid: {display: false}, ticks: {color: "#929eae", font: {size: 9}}},
        y: {beginAtZero: true, grid: {color: "#eff2f6"}, ticks: {color: "#929eae", font: {size: 9}}}
      }
    }
  });
}

function drawBuildingChart(data) {
  const ctx = document.getElementById("buildingChart");
  if (buildingChart) buildingChart.destroy();
  buildingChart = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: data.building_labels,
      datasets: [{
        data: data.building_values,
        backgroundColor: palette,
        borderWidth: 0,
        hoverOffset: 5
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "69%",
      plugins: {legend: {display: false}}
    }
  });

  document.getElementById("buildingLegend").innerHTML = data.building_labels.map((name, i) =>
    `<span style="--legend:${palette[i % palette.length]}">${name}</span>`
  ).join("");
}

function fillRecords(records) {
  const body = document.getElementById("recordsBody");
  if (!records.length) {
    body.innerHTML = '<tr><td colspan="3">No records available.</td></tr>';
    return;
  }
  body.innerHTML = records.map(row => `
    <tr>
      <td>${row.date}</td>
      <td>${escapeHtml(row.building)}</td>
      <td>${numberFormat(row.energy)} kWh</td>
    </tr>
  `).join("");
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
  })[char]);
}

document.getElementById("applyFilter").addEventListener("click", loadDashboard);
document.getElementById("clearFilter").addEventListener("click", () => {
  document.getElementById("startDate").value = "";
  document.getElementById("endDate").value = "";
  loadDashboard();
});

loadDashboard();
