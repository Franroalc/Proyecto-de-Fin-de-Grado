import React from 'react';
import { calendarCell, calendarShiftHours, shiftColors } from '../features/cuadrante/calendarCells';
import { calendarWeeks } from '../features/cuadrante/calendarWeeks';
import { nombres } from '../shared/etiquetas';
import { download } from '../shared/json';
import { CampoConAyuda } from '../shared/ui/CampoConAyuda';

const labels = { M: 'Mañana', T: 'Tarde', N: 'Noche', S: 'Saliente', D: 'Descanso', G12: 'Guardia 12 h', G24: 'Guardia 24 h' };
const title = key => nombres[key] ?? key.replaceAll('_', ' ');

const pesoDelCriterio = 'El resultado se multiplica por el peso de este criterio en Configuración. Cuanto más bajo sea el valor, mejor. Un peso de 0 desactiva el criterio.';
const calculoEquidad = 'Se divide la carga de cada profesional por su fracción de jornada (por ejemplo, 0,5 para media jornada) y se calcula cuánto se aleja, en promedio, de la media de toda la plantilla. Se incluye a quienes no tienen turnos asignados.';
const metricas = {
  preferencias: {
    titulo: 'Preferencias',
    ayuda: `Mide el coste de las preferencias incumplidas. Para cada preferencia del periodo, se comprueba si el turno o estado solicitado (por ejemplo, descanso) aparece en la fecha indicada. Si no aparece, se suma la importancia asignada a esa preferencia. ${pesoDelCriterio}`,
  },
  equidad_horas: {
    titulo: 'Equidad de horas',
    ayuda: `Mide el reparto de las horas totales de los turnos nuevos asignados. ${calculoEquidad} ${pesoDelCriterio}`,
  },
  equidad_noches: {
    titulo: 'Equidad de noches',
    ayuda: `Mide el reparto de los turnos nuevos nocturnos. Se cuentan los turnos de tipo N y los marcados como «Cuenta como noche». ${calculoEquidad} ${pesoDelCriterio}`,
  },
  equidad_festivos: {
    titulo: 'Equidad de festivos',
    ayuda: `Mide el reparto de los turnos nuevos marcados como «Festivo». Cada turno marcado cuenta una vez. ${calculoEquidad} ${pesoDelCriterio}`,
  },
};

export function CuadrantePage({ result, weekIndex, setWeekIndex, setError, onReviewTeam }) {
  const weeks = React.useMemo(() => result ? calendarWeeks(result.horizonte) : [], [result]);
  const shiftHours = React.useMemo(() => calendarShiftHours(result?.asignaciones ?? []), [result]);
  const days = weeks[weekIndex] ?? [];

  async function exportCalendar() {
    try {
      const { saveCalendar } = await import('../features/cuadrante/calendarPdf');
      saveCalendar(result, labels, weeks);
    } catch {
      setError('No se pudo descargar el calendario PDF. Vuelve a intentarlo.');
    }
  }

  return <section className="panel">
    <div className="panel-heading">
      <div><h2>Cuadrante del equipo</h2></div>
      {result && <div className="actions">
        <button className="primary" onClick={exportCalendar}>
          {weeks.length > 1 ? "Descargar PDF semanales (ZIP) ↓" : "Descargar calendario PDF ↓"}
        </button>
        <button onClick={() => download('cuadrante.json', result)}>Exportar JSON ↓</button>
      </div>}
    </div>
    {!result ? <div className="empty"><h3>Aún no hay un cuadrante</h3><p>Revisa la plantilla y las coberturas, ajusta las restricciones<br/>y genera una propuesta con el optimizador.</p><button onClick={onReviewTeam}>Revisar plantilla →</button></div> : <>
      <div className={`alert ${result.factible ? 'success' : ''}`}><strong>{result.factible ? 'Solución factible' : 'No se ha encontrado una solución factible'}</strong> · {result.generaciones_ejecutadas} generaciones · {result.duracion_segundos.toFixed(2)} s{!result.factible && <p>La propuesta contiene incumplimientos. Esto no demuestra que el problema sea imposible.</p>}</div>
      {weeks.length > 1 && <label>Semana del cuadrante <select value={weekIndex} onChange={e => setWeekIndex(Number(e.target.value))}>
        {weeks.map((week, i) => <option key={week[0]} value={i}>Semana {i + 1} · {week[0]} al {week.at(-1)}</option>)}
      </select></label>}
      <div className="table-wrap">
        <table className="calendar">
          <thead><tr><th>Profesional</th>{days.map(day => <th key={day}>{new Date(day + 'T12:00:00').toLocaleDateString('es-ES', { weekday: 'short', day: 'numeric', month: 'short' })}</th>)}</tr></thead>
          <tbody>{result.calendario.map(person => <tr key={person.enfermero_id}>
            <th scope="row">{person.nombre}<small>{person.enfermero_id}</small></th>
            {days.map(day => <td key={day}>
              {calendarCell(person, day, shiftHours).map(({ code, times }, i) => {
                const [backgroundColor, color] = shiftColors[code] ?? shiftColors.D;
                return <div key={i} className="calendar-shift" style={{ backgroundColor, color }}>
                  <strong>{labels[code] ?? code}</strong>
                  {times.map(time => <span key={time}>{time}</span>)}
                </div>;
              })}
            </td>)}
          </tr>)}</tbody>
        </table>
      </div>
      <h3>Diagnóstico</h3>{result.evaluacion.incumplimientos.length === 0 ? <p>Sin incumplimientos duros en los datos suministrados.</p> : <ul className="issues">{result.evaluacion.incumplimientos.map((item, i) => <li key={i}><strong>{item.codigo}</strong> · {item.detalle}{item.enfermero_id && ` (${item.enfermero_id})`}</li>)}</ul>}
      <div className="metrics">
        {Object.entries(result.evaluacion.desglose_blandas).map(([key, value]) => {
          const metrica = metricas[key];
          return metrica ? (
            <CampoConAyuda key={key} titulo={metrica.titulo} ayuda={metrica.ayuda}>
              <output><strong>{value.toFixed(2)}</strong></output>
            </CampoConAyuda>
          ) : <div key={key}><span>{title(key)}</span><strong>{value.toFixed(2)}</strong></div>;
        })}
      </div>
      <details><summary>Evolución del optimizador · coste blando {result.evaluacion.penalizacion_blanda.toFixed(2)}</summary><div className="table-wrap"><table><thead><tr><th>Generación</th><th>Incumplimientos</th><th>Coste blando</th></tr></thead><tbody>{result.evolucion.map(row => <tr key={row.generacion}><td>{row.generacion}</td><td>{row.incumplimientos_duros}</td><td>{row.penalizacion_blanda.toFixed(2)}</td></tr>)}</tbody></table></div></details>
    </>}
  </section>;
}
