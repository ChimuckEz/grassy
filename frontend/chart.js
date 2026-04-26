/* ── Garden Admin — Chart.js Configuration ────────────────── */

const EVENT_COLORS = {
  planted:  '#437a22',
  watered:  '#006494',
  repotted: '#d19900',
  sprouted: '#6daa45',
  bloomed:  '#a13544',
  died:     '#7a7974',
  note:     '#7a39bb',
};

const EVENT_ICONS = {
  planted:  '\u{1F331}',
  watered:  '\u{1F4A7}',
  repotted: '\u{1FAB4}',
  sprouted: '\u{1F33F}',
  bloomed:  '\u{1F338}',
  died:     '\u{1F480}',
  note:     '\u{1F4DD}',
};

const EVENT_LABELS = {
  planted:  'Посев',
  watered:  'Полив',
  repotted: 'Пересадка',
  sprouted: 'Всходы',
  bloomed:  'Цветение',
  died:     'Гибель',
  note:     'Заметка',
};

window.gardenChart = {
  instance: null,

  init(canvasId) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;

    this.instance = new Chart(ctx, {
      type: 'scatter',
      data: { datasets: [] },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: {
            type: 'time',
            time: {
              unit: 'day',
              tooltipFormat: 'dd.MM.yyyy',
              displayFormats: { day: 'dd.MM' }
            },
            title: { display: true, text: 'Дата' },
            grid: { color: 'rgba(148,163,184,0.15)' },
          },
          y: {
            type: 'linear',
            ticks: {
              stepSize: 1,
              callback: function(value) {
                const labels = this.chart._gardenYLabels;
                return labels ? (labels[value] || '') : value;
              }
            },
            title: { display: false },
            grid: { color: 'rgba(148,163,184,0.15)' },
          }
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: function(ctx) {
                const raw = ctx.raw;
                if (!raw) return '';
                const lines = [];
                const icon = EVENT_ICONS[raw.eventType] || '';
                const label = EVENT_LABELS[raw.eventType] || raw.eventType;
                const date = raw.date
                  ? new Date(raw.date + 'T00:00:00').toLocaleDateString('ru-RU')
                  : '';
                lines.push((date ? date + ' ' : '') + icon + ' ' + label);
                if (raw.plantName) lines.push('Растение: ' + raw.plantName);
                lines.push('Заметка: ' + (raw.note || '-'));
                return lines;
              }
            }
          }
        }
      }
    });
  },

  update(apiData, mode) {
    if (!this.instance) return;
    if (!apiData || !apiData.datasets) {
      this.instance.data.datasets = [];
      this.instance.update();
      return;
    }

    const yLabels = {};
    const datasets = [];

    if (mode === 'plant') {
      apiData.datasets.forEach((ds, yIndex) => {
        yLabels[yIndex] = ds.plant_name;

        // One scatter dataset per event type for proper coloring
        const byType = {};
        (ds.events || []).forEach(ev => {
          if (!byType[ev.type]) byType[ev.type] = [];
          byType[ev.type].push({
            x: ev.date,
            y: yIndex,
              date: ev.date,
            eventType: ev.type,
            plantName: ds.plant_name,
              note: ev.note || null,
          });
        });

        for (const [evType, points] of Object.entries(byType)) {
          datasets.push({
            label: ds.plant_name + ' - ' + (EVENT_LABELS[evType] || evType),
            data: points,
            backgroundColor: EVENT_COLORS[evType] || '#94a3b8',
            borderColor: EVENT_COLORS[evType] || '#94a3b8',
            pointRadius: 8,
            pointHoverRadius: 11,
            showLine: false,
          });
        }
      });
    } else {
      // group mode: aggregate by group
      const store = Alpine.store('garden');
      const groupMap = {};
      const selectedGroupId = store.chartGroupId ? Number(store.chartGroupId) : null;

      apiData.datasets.forEach(ds => {
        // Find groups for this plant
        const plant = store.plants.find(p => p.id === ds.plant_id);
        const allGroupIds = plant ? (plant.group_ids || []) : [];
        const gids = selectedGroupId
          ? allGroupIds.filter(gid => gid === selectedGroupId)
          : allGroupIds;

        gids.forEach(gid => {
          if (!groupMap[gid]) {
            groupMap[gid] = { name: store.groupName(gid), events: [] };
          }
          (ds.events || []).forEach(ev => {
            groupMap[gid].events.push({
              ...ev,
              plantName: ds.plant_name,
            });
          });
        });
      });

      let yIndex = 0;
      for (const [gid, gdata] of Object.entries(groupMap)) {
        yLabels[yIndex] = gdata.name;

        const byType = {};
        gdata.events.forEach(ev => {
          if (!byType[ev.type]) byType[ev.type] = [];
          byType[ev.type].push({
            x: ev.date,
            y: yIndex,
              date: ev.date,
            eventType: ev.type,
            plantName: ev.plantName,
              note: ev.note || null,
          });
        });

        for (const [evType, points] of Object.entries(byType)) {
          datasets.push({
            label: gdata.name + ' - ' + (EVENT_LABELS[evType] || evType),
            data: points,
            backgroundColor: EVENT_COLORS[evType] || '#94a3b8',
            borderColor: EVENT_COLORS[evType] || '#94a3b8',
            pointRadius: 8,
            pointHoverRadius: 11,
            showLine: false,
          });
        }
        yIndex++;
      }
    }

    this.instance._gardenYLabels = yLabels;
    this.instance.data.datasets = datasets;

    // Adjust Y axis
    const maxY = Object.keys(yLabels).length;
    this.instance.options.scales.y.min = -0.5;
    this.instance.options.scales.y.max = maxY - 0.5;

    this.instance.update();
  },

  destroy() {
    if (this.instance) {
      this.instance.destroy();
      this.instance = null;
    }
  }
};

