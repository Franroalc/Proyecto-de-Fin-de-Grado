export function calendarWeeks({ inicio, fin }) {
  const weeks = [];
  const day = new Date(inicio + 'T12:00:00Z');
  for (let iso = inicio; iso <= fin; iso = day.toISOString().slice(0, 10)) {
    if (!weeks.length || weeks.at(-1).length === 7) weeks.push([]);
    weeks.at(-1).push(iso);
    day.setUTCDate(day.getUTCDate() + 1);
  }
  return weeks;
}
