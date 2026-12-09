const chartData = JSON.parse(document.getElementById('chart-data').textContent);
function detailUrl(filter) {
  const url = new URL(location.href);
  const [name, value] = filter.split('=');
  url.searchParams.delete('month');
  url.searchParams.delete('product');
  url.searchParams.delete('day');
  url.searchParams.set(name, value);
  url.hash = 'details';
  return url;
}
document.querySelectorAll('.drill-link').forEach(link => {
  link.href = detailUrl(link.dataset.filter);
});
chartData.forEach((data, index) => {
  const canvas = document.getElementById(`chart-${index}`);
  if (!canvas) return;
  if (typeof Chart === 'undefined') {
    canvas.parentElement.textContent = 'Không tải được biểu đồ. Vui lòng xem bảng số liệu bên dưới hoặc tải lại trang.';
    return;
  }
  const scales = {y: {beginAtZero: true, grid: {color: '#dfe2d5'}}, x: {grid: {display: false}}};
  if (data.stacked) {
    scales.x.stacked = true;
    scales.y.stacked = true;
    data.datasets.forEach(dataset => { dataset.stack = dataset.type === 'line' ? 'total' : 'shares'; });
  }
  if (data.datasets.some(dataset => dataset.yAxisID === 'rate')) {
    scales.rate = {position: 'right', min: 0, max: 100, grid: {drawOnChartArea: false}};
  }
  new Chart(canvas, {
    type: data.type,
    data: {labels: data.labels, datasets: data.datasets},
    options: {
      responsive: true, maintainAspectRatio: false,
      animation: !matchMedia('(prefers-reduced-motion: reduce)').matches,
      indexAxis: data.horizontal ? 'y' : 'x', scales,
      plugins: {
        legend: {position: 'bottom', labels: {boxWidth: 10, font: {size: 10}}},
        tooltip: {
          callbacks: {
            afterBody(context) {
              if (!context.length) return [];
              const row = data.rows[context[0].dataIndex];
              return data.headers.slice(data.datasets.length).map((label, offset) =>
                `${label}: ${row.values[data.datasets.length + offset].toLocaleString('vi-VN')}`);
            }
          }
        }
      },
      onClick(event, elements) {
        if (elements.length && data.links[elements[0].index]) {
          location.href = detailUrl(data.links[elements[0].index]);
        }
      }
    }
  });
});
