import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { recuperarEscenario } from './features/datos/escenarios';
import { api } from './shared/api';
import './shared/styles.css';
import { calendarWeeks } from './features/cuadrante/calendarWeeks';
import { calendarCell, calendarShiftHours, shiftColors } from './features/cuadrante/calendarCells';
import { CampoConAyuda } from './shared/ui/CampoConAyuda';
import { nombres, reglasIniciales, titulosCortos } from './shared/etiquetas';
import { Turnos } from './features/turnos/Turnos';
import { Disponibilidad } from './features/plantilla/Disponibilidad';

const labels = { M: 'Mañana', T: 'Tarde', N: 'Noche', S: 'Saliente', D: 'Descanso', G12: 'Guardia 12 h', G24: 'Guardia 24 h' };
const pretty = value => JSON.stringify(value, null, 2);
const title = key => nombres[key] ?? key.replaceAll('_', ' ');
const DIA_MS = 86_400_000;
const parametrosAnuales = { tam_poblacion: 3, generaciones: 1, elitismo: 1, semilla: 42 };
function download(name, value) {
  const url = URL.createObjectURL(new Blob([pretty(value)], { type: 'application/json' }));
  const link = document.createElement('a'); link.href = url; link.download = name; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function NumberField({ campo, value, onChange, ...props }) {
  return <CampoConAyuda titulo={titulosCortos[campo]} ayuda={nombres[campo]}><input type="number" step="any" value={value ?? ''} onChange={e => onChange(e.target.value === '' ? null : Number(e.target.value))} {...props}/></CampoConAyuda>;
}
function App() {
  const [data, setData] = useState(null), [tab, setTab] = useState('Cuadrante');
  const [result, setResult] = useState(null), [error, setError] = useState(''), [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false), [loading, setLoading] = useState(true), [draft, setDraft] = useState('');
  const [weekIndex, setWeekIndex] = useState(0);
  const [trabajo, setTrabajo] = useState(null), [limite, setLimite] = useState(300);
  async function load() {
    setLoading(true); setError('');
    try { const next = await api('ejemplo'); setData(next); setDraft(pretty(next.problema)); setResult(null); setNotice('Ejemplo ficticio cargado. Revisa los datos antes de generar.'); }
    catch (e) { setError(e.message); } finally { setLoading(false); }
  }
  useEffect(() => { load(); }, []);
  function update(next) { setData(next); setDraft(pretty(next.problema)); setResult(null); setNotice('Datos modificados. Genera un nuevo cuadrante.'); setError(''); }
  function problemChange(key, value) { update({ ...data, problema: { ...data.problema, [key]: value } }); }
  async function run() {
    const invalid = document.querySelector('.content input:invalid, .content select:invalid');
    if (invalid) {
      for (let parent = invalid.parentElement; parent; parent = parent.parentElement) {
        if (parent.tagName === 'DETAILS') parent.open = true;
      }
      invalid.focus(); invalid.reportValidity(); return;
    }
    setBusy(true); setError(''); setNotice('Optimizando las asignaciones. Esta operación puede tardar unos minutos.'); setResult(null);
    try {
      const generaciones = data.configuracion.generaciones;
      const { id } = await api('trabajos', { ...data, limite_segundos: limite });
      setTrabajo({ id, generaciones });
      while (true) {
        const estado = await api('trabajos/' + id);
        if (estado.estado === 'completo') {
          setWeekIndex(0); setResult(estado.resultado);
          setTab('Cuadrante');
          setNotice(`Planificación terminada en la generación ${estado.resultado.generaciones_ejecutadas} de un máximo de ${generaciones}.`);
          break;
        }
        if (estado.estado !== 'ejecutando') {
          if (estado.estado === 'error') throw new Error('No se pudo completar la planificación.');
          setNotice(estado.estado === 'cancelado' ? 'Planificación cancelada.' : `Se alcanzó el límite de ${limite} s. En Configuración puedes aumentar el tiempo máximo o reducir la población y las generaciones.`);
          break;
        }
        setTrabajo({ ...estado, generaciones });
        await new Promise(resolve => setTimeout(resolve, 500));
      }
    }
    catch (e) { setError(e.message); setNotice(''); } finally { setTrabajo(null); setBusy(false); }
  }
  async function exportCalendar() {
    try {
      const { saveCalendar } = await import('./features/cuadrante/calendarPdf');
      saveCalendar(result, labels, weeks);
    } catch {
      setError('No se pudo descargar el calendario PDF. Vuelve a intentarlo.');
    }
  }
  async function apply(text, archivo = false) {
    setBusy(true); setError('');
    try { const problem = JSON.parse(text.replace(/^\uFEFF/, ''));
      if (archivo && problem?.formato) {
        const escenario = await recuperarEscenario(problem);
        update(escenario.datos);
        setLimite(escenario.limite);
        setWeekIndex(0); setResult(escenario.resultado);
        if (escenario.resultado) setTab('Cuadrante');
        setNotice('Escenario recuperado.');
        return;
      }
      const anual = archivo && (Date.parse(problem?.fin) - Date.parse(problem?.inicio)) / DIA_MS + 1 >= 365;
      const configuracion = anual ? { ...data.configuracion, ...parametrosAnuales } : data.configuracion;
      const entrada = { problema: problem, configuracion };
      await api('validar', entrada);
      update(entrada);
      setNotice(anual
        ? 'Datos validados y aplicados. Para el horizonte anual se han seleccionado 3 cuadrantes por generación y 1 generación. Puedes ajustar estos parámetros en Configuración.'
        : 'Datos validados y aplicados.');
    }
    catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  const problem = data?.problema;
  const weeks = React.useMemo(() => result ? calendarWeeks(result.horizonte) : [], [result]);
  const shiftHours = React.useMemo(() => calendarShiftHours(result?.asignaciones ?? []), [result]);
  const days = weeks[weekIndex] ?? [];
  const dirty = data && draft !== pretty(problem);
  return <div className="layout">
    <aside><a className="brand" href="/">✳ <span>turnia<small>GESTIÓN DE TURNOS</small></span></a><div className="service">URGENCIAS<span>Planificación de enfermería</span></div><nav aria-label="Secciones">{['Cuadrante', 'Plantilla', 'Coberturas', 'Historial', 'Configuración', 'Datos JSON'].map((name, i) => <button key={name} aria-current={tab === name ? 'page' : undefined} className={tab === name ? 'active' : ''} onClick={() => setTab(name)}><span>0{i + 1}</span>{name}</button>)}</nav><p className="aside-note">Planificar mejor.<br/>Cuidar mejor.</p><small>TFG · Prototipo local</small></aside>
    <main>
      <section className="heading"><div><p className="eyebrow">ORGANIZACIÓN ASISTENCIAL</p><h1>{tab === 'Cuadrante' ? 'Cada turno, en su sitio.' : tab}</h1><p className="muted">Organiza el equipo y encuentra una distribución equilibrada.</p></div><button className="primary" onClick={run} disabled={!data || busy || loading || dirty}>{busy ? 'Procesando…' : 'Generar cuadrante ↗'}</button></section>
      {error && <div className="alert error" role="alert">{error}</div>}
      {trabajo && <section className="notice planning-progress" aria-label="Progreso de la planificación">
        <p role="status">{trabajo.progreso
          ? `Generación ${trabajo.progreso.generacion} de ${trabajo.generaciones} · ${trabajo.progreso.incumplimientos_duros} incumplimientos duros`
          : 'Preparando la población inicial…'}</p>
        <progress aria-label="Generaciones evaluadas" max={trabajo.generaciones + 1}
          value={trabajo.progreso ? trabajo.progreso.generacion + 1 : undefined}/>
        <button onClick={async () => {
          try { await api('trabajos/' + trabajo.id + '/cancelar', {}); }
          catch (e) { setError(e.message); }
        }}>Cancelar planificación</button>
      </section>}
      <div aria-live="polite">{notice && <div className="notice">{notice}</div>}</div>
      {loading ? <p>Cargando datos del backend…</p> : !problem ? <button onClick={load}>Reintentar conexión</button> : <>
        <div className="stats"><article><span>Equipo asistencial</span><strong>{problem.enfermeros.length}<small> profesionales</small></strong></article><article><span>Cobertura solicitada</span><strong>{problem.turnos.reduce((n, t) => n + t.cobertura_minima, 0)}<small> plazas</small></strong></article><article><span>Horizonte de planificación</span><strong className="dates">{problem.inicio} <span>→</span> {problem.fin}</strong></article></div>
        {dirty && <div className="alert">Hay cambios JSON pendientes. Aplícalos o descártalos en Datos JSON antes de generar.</div>}
        <fieldset aria-label={tab} disabled={busy || loading || (dirty && tab !== 'Datos JSON')} className="content">
        {tab === 'Cuadrante' && <section className="panel"><div className="panel-heading"><div><h2>Cuadrante del equipo</h2></div>{result && <div className="actions"><button className="primary" onClick={exportCalendar}>{weeks.length > 1 ? "Descargar PDF semanales (ZIP) ↓" : "Descargar calendario PDF ↓"}</button><button onClick={() => download('cuadrante.json', result)}>Exportar JSON ↓</button></div>}</div>
          {!result ? <div className="empty"><h3>Aún no hay un cuadrante</h3><p>Revisa la plantilla y las coberturas, ajusta las restricciones<br/>y genera una propuesta con el optimizador.</p><button onClick={() => setTab('Plantilla')}>Revisar plantilla →</button></div> : <>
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
            <div className="metrics">{Object.entries(result.evaluacion.desglose_blandas).map(([key, value]) => <div key={key}><span>{title(key)}</span><strong>{value.toFixed(2)}</strong></div>)}</div>
            <details><summary>Evolución del optimizador · coste blando {result.evaluacion.penalizacion_blanda.toFixed(2)}</summary><div className="table-wrap"><table><thead><tr><th>Generación</th><th>Incumplimientos</th><th>Coste blando</th></tr></thead><tbody>{result.evolucion.map(row => <tr key={row.generacion}><td>{row.generacion}</td><td>{row.incumplimientos_duros}</td><td>{row.penalizacion_blanda.toFixed(2)}</td></tr>)}</tbody></table></div></details>
          </>}
        </section>}
        {tab === 'Plantilla' && <section className="panel"><div className="panel-heading"><div><h2>Profesionales</h2><p className="muted">Indica la jornada de cada profesional. Deja en blanco los máximos que no quieras aplicar.</p></div><button onClick={() => problemChange('enfermeros', [...problem.enfermeros, { id: crypto.randomUUID(), nombre: 'Nuevo profesional', contrato: { fraccion_jornada: 1 }, competencias: [], ausencias: [], preferencias: [] }])}>+ Añadir profesional</button></div><div className="people">{problem.enfermeros.map((person, index) => <article className="person" key={person.id}><div className="avatar">{person.nombre.slice(0, 2).toUpperCase()}</div><div className="person-fields"><label>Nombre<input value={person.nombre} onChange={e => problemChange('enfermeros', problem.enfermeros.map((p, i) => i === index ? { ...p, nombre: e.target.value } : p))}/></label><small>{person.id}</small><div className="fields">{['fraccion_jornada', 'max_horas_semanales', 'max_horas_mensuales', 'max_horas_anuales', 'max_turnos_periodo'].map(key => <NumberField key={key} campo={key} value={person.contrato?.[key] ?? (key === 'fraccion_jornada' ? 1 : null)} min="0" onChange={value => problemChange('enfermeros', problem.enfermeros.map((p, i) => i === index ? { ...p, contrato: { ...p.contrato, [key]: value } } : p))}/>)}</div><p className="muted">{person.ausencias?.length || 0} ausencias · {person.preferencias?.length || 0} preferencias · {person.competencias?.join(', ') || 'Sin competencias'}</p><Disponibilidad persona={person} inicio={problem.inicio} editar={campos => problemChange('enfermeros', problem.enfermeros.map(p => p.id === person.id ? { ...p, ...campos } : p))}/> <button className="danger" disabled={problem.historial?.some(a => a.enfermero_id === person.id)} onClick={() => problemChange('enfermeros', problem.enfermeros.filter((_, i) => i !== index))}>Eliminar</button>{problem.historial?.some(a => a.enfermero_id === person.id) && <p>Retira primero sus asignaciones en Historial para eliminar este profesional.</p>}</div></article>)}</div></section>}
        {['Coberturas','Historial'].includes(tab) && <Turnos key={tab} problema={problem} historial={tab === 'Historial'} cambiar={problemChange}/>}
        {tab === 'Configuración' && <section className="panel"><h2>Políticas del centro</h2><div className="fields">{Object.entries({ ...reglasIniciales, ...problem.restricciones }).map(([key, value]) => <NumberField key={key} campo={key} min="0" value={value} onChange={n => problemChange('restricciones', { ...problem.restricciones, [key]: n })}/>)}</div><h2>Optimización</h2><div className="fields"><NumberField campo="limite_segundos" min="1" max="3600" step="1" required value={limite} onChange={setLimite}/>{Object.entries(data.configuracion).map(([key, value]) => <NumberField key={key} campo={key} value={value} onChange={n => update({ ...data, configuracion: { ...data.configuracion, [key]: n } })}/>)}</div><p className="muted">La semilla permite reproducir los resultados. Máximos locales: población 100 y generaciones 200.</p></section>}
        {tab === 'Datos JSON' && <section className="panel"><h2>Datos completos de planificación</h2><p className="muted">Edita plantilla, turnos, ausencias, preferencias, restricciones e historial. Usa Exportar entrada para guardar los datos del problema e Importar JSON para volver a abrirlos.</p><div className="actions"><label className="file-button">Importar JSON<input type="file" accept=".json,application/json" onChange={async e => { const file = e.target.files[0]; if (file) { try { await apply(await file.text(), true); } catch (err) { setError(err.message); } } e.target.value = ''; }}/></label><button onClick={() => download('planificacion.json', problem)}>Exportar entrada ↓</button><button onClick={load}>Cargar ejemplo</button></div><label>Datos del problema<textarea spellCheck="false" value={draft} onChange={e => setDraft(e.target.value)}/></label><div className="actions"><button className="primary" onClick={() => apply(draft)}>Validar y aplicar</button><button disabled={!dirty} onClick={() => setDraft(pretty(problem))}>Descartar cambios JSON</button></div></section>}
        </fieldset><footer>Datos de demostración · Las políticas deben validarse con el centro. Los cambios permanecen en esta sesión; exporta la entrada para conservarlos.</footer>
      </>}
    </main>
  </div>;
}
createRoot(document.getElementById('root')).render(<App/>);
