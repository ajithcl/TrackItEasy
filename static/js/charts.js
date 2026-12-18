// Bar charts on the Summary page. The data is in #chart-data; each <canvas data-chart="name"> draws one.
// data-kind="bar" draws horizontal bars, anything else columns; data-money="1" formats rupees.
(function () {
    "use strict";

    var source = document.getElementById("chart-data");
    if (!source) { return; }
    var canvases = document.querySelectorAll("canvas[data-chart]");

    if (!window.Chart) {   // the CDN didn't load
        canvases.forEach(function (canvas) {
            canvas.parentElement.textContent = "Couldn't load the chart. Check your connection and reload.";
        });
        return;
    }

    var data = JSON.parse(source.textContent);
    var styles = getComputedStyle(document.documentElement);
    var color = styles.getPropertyValue("--app-primary").trim();
    var hoverColor = styles.getPropertyValue("--app-primary-hover").trim();
    var muted = styles.getPropertyValue("--app-muted").trim();
    var grid = styles.getPropertyValue("--app-border").trim();
    var compact = new Intl.NumberFormat("en-IN", {notation: "compact", maximumFractionDigits: 1});

    window.Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
    window.Chart.defaults.color = muted;

    canvases.forEach(function (canvas) {
        var series = data[canvas.dataset.chart];
        var horizontal = canvas.dataset.kind === "bar";
        var money = canvas.dataset.money === "1";
        var valueAxis = {
            beginAtZero: true,
            grid: {color: grid},
            border: {display: false},
            ticks: {precision: 0, callback: function (v) { return (money ? "\u20b9" : "") + compact.format(v); }}
        };
        var labelAxis = {grid: {display: false}, border: {color: grid}};

        new window.Chart(canvas, {
            type: "bar",
            data: {
                labels: series.labels,
                datasets: [{data: series.values, backgroundColor: color, hoverBackgroundColor: hoverColor, borderRadius: 4, maxBarThickness: 24}]
            },
            options: {
                indexAxis: horizontal ? "y" : "x",
                maintainAspectRatio: false,
                // Hovering anywhere along a bar's row or column shows its value.
                interaction: {mode: "index", intersect: false, axis: horizontal ? "y" : "x"},
                scales: horizontal ? {x: valueAxis, y: labelAxis} : {x: labelAxis, y: valueAxis},
                plugins: {
                    legend: {display: false},
                    tooltip: {
                        displayColors: false,
                        callbacks: {
                            label: function (item) {
                                var v = series.values[item.dataIndex];
                                return money ? window.formatINR(v) : String(v);
                            }
                        }
                    }
                }
            }
        });
    });
})();
