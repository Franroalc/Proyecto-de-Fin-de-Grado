import { jsPDF } from 'jspdf';

const palette = {
  M: ['#fbefd2', '#785619'], T: ['#dceee6', '#347059'], N: ['#e4e6f7', '#56518d'],
  S: ['#e7eff5', '#426880'], D: ['#f1f3f0', '#536558'],
  G12: ['#f5e5df', '#884d35'], G24: ['#f5e5df', '#884d35'],
};
const dateLabel = (iso, options) => new Date(iso + 'T12:00:00Z')
  .toLocaleDateString('es-ES', { ...options, timeZone: 'UTC' });

export function calendarPdf(result, labels) {
  const pdf = new jsPDF({ orientation: 'landscape', format: 'a4', compress: true });
  const weeks = [];
  const hours = new Map();
  for (const shift of result.asignaciones) {
    const key = JSON.stringify([shift.enfermero_id, shift.inicio.slice(0, 10), shift.tipo]);
    const interval = shift.inicio.slice(11, 16) + '–' + shift.fin.slice(11, 16)
      + (shift.fin.slice(0, 10) > shift.inicio.slice(0, 10) ? ' (+1)' : '');
    if (!hours.has(key)) hours.set(key, new Set());
    hours.get(key).add(interval);
  }
  const day = new Date(result.horizonte.inicio + 'T12:00:00Z');
  while (day.toISOString().slice(0, 10) <= result.horizonte.fin) {
    const column = (day.getUTCDay() + 6) % 7;
    if (!weeks.length || column === 0) weeks.push(Array(7).fill(null));
    weeks.at(-1)[column] = day.toISOString().slice(0, 10);
    day.setUTCDate(day.getUTCDate() + 1);
  }
  const left = 12, names = 52, width = 31.5;
  function write(value, x, y, size, color, bold = false) {
    pdf.setFont('helvetica', bold ? 'bold' : 'normal');
    pdf.setFontSize(size).setTextColor(color).text(value, x, y);
  }
  let pages = 0;
  for (const week of weeks) {
    const dates = week.filter(Boolean);
    let y;
    function startPage() {
      if (pages++) pdf.addPage();
      pdf.setFillColor('#244b3d').rect(0, 0, 297, 34, 'F');
      write('turnia', left, 12, 15, '#ffffff', true);
      write('Cuadrante de urgencias', left, 25, 24, '#ffffff', true);
      const format = { day: 'numeric', month: 'short', year: 'numeric' };
      write(dates.map(d => dateLabel(d, format)).filter((_, i) => i === 0 || i === dates.length - 1).join('  –  '), 190, 24, 13, '#ffffff');
      write(result.factible ? 'Equipo de enfermería' : 'Propuesta con incumplimientos · Pendiente de revisión', left, 44, 12, result.factible ? '#244b3d' : '#884d35', true);
      write('Profesional', left, 56, 10, '#244b3d', true);
      week.forEach((d, i) => {
        if (d) write(dateLabel(d, { weekday: 'short', day: 'numeric', month: 'short' }), left + names + i * width, 56, 10, '#244b3d', true);
      });
      y = 60;
      write('Saliente indica la continuación de un turno anterior.   (+1) indica que el turno termina al día siguiente.', left, 200, 9, '#536558');
      write(String(pages), 279, 200, 9, '#536558');
    }
    startPage();
    for (const person of result.calendario) {
      pdf.setFont('helvetica', 'bold').setFontSize(11);
      const name = pdf.splitTextToSize(person.nombre, names - 4);
      pdf.setFont('helvetica', 'normal').setFontSize(8);
      const id = pdf.splitTextToSize(person.enfermero_id, names - 4);
      const cells = week.map(d => (person.dias[d] || []).map(code => ({
        code, times: [...(hours.get(JSON.stringify([person.enfermero_id, d, code])) || [])].sort()
      })));
      const height = Math.max(17, name.length * 5 + id.length * 3.5 + 5,
        ...cells.map(entries => 4 + entries.reduce((h, e) => h + 7 + 4 * e.times.length, 0)));
      if (y + height > 192 && y > 60) startPage();
      pdf.setDrawColor('#dce5df').line(left, y, 284, y);
      write(name, left, y + 6, 11, '#244b3d', true);
      write(id, left, y + 6 + name.length * 5, 8, '#536558');
      cells.forEach((entries, i) => {
        const x = left + names + i * width;
        let top = y + 2;
        for (const { code, times } of entries) {
          const [fill, ink] = palette[code];
          pdf.setFillColor(fill).roundedRect(x, top, width - 2, 6 + times.length * 4, 1.3, 1.3, 'F');
          write(labels[code], x + 2, top + 4.4, 10, ink, true);
          times.forEach((t, n) => write(t, x + 2, top + 8.5 + n * 4, 8, ink));
          top += 7 + times.length * 4;
        }
      });
      y += height;
    }
  }
  return pdf;
}
