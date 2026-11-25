export const shiftColors = {
  M: ['#fbefd2', '#785619'], T: ['#dceee6', '#347059'], N: ['#e4e6f7', '#56518d'],
  S: ['#e7eff5', '#426880'], D: ['#f1f3f0', '#536558'],
  G12: ['#f5e5df', '#884d35'], G24: ['#f5e5df', '#884d35'],
};

function shiftKey(personId, day, code) {
  return JSON.stringify([personId, day, code]);
}

export function calendarShiftHours(assignments) {
  const hours = new Map();
  for (const shift of assignments) {
    const day = shift.inicio.slice(0, 10);
    const key = shiftKey(shift.enfermero_id, day, shift.tipo);
    const interval = shift.inicio.slice(11, 16) + '–' + shift.fin.slice(11, 16)
      + (shift.fin.slice(0, 10) > day ? ' (+1)' : '');
    if (!hours.has(key)) hours.set(key, new Set());
    hours.get(key).add(interval);
  }
  return hours;
}

export function calendarCell(person, day, hours) {
  return (person.dias[day] ?? []).map(code => ({
    code,
    times: [...(hours.get(shiftKey(person.enfermero_id, day, code)) ?? [])].sort(),
  }));
}
