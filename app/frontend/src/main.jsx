import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { api } from './api';
import './styles.css';
import { Disponibilidad } from './formularios';

const labels = { M: 'Mañana', T: 'Tarde', N: 'Noche', S: 'Saliente', D: 'Descanso', G12: 'Guardia 12 h', G24: 'Guardia 24 h' };
const pretty = value => JSON.stringify(value, null, 2);
const title = key => key.replaceAll('_', ' ');
function download(name, value) {
  const url = URL.createObjectURL(new Blob([pretty(value)], { type: 'application/json' }));
  const link = document.createElement('a'); link.href = url; link.download = name; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function NumberField({ label, value, onChange, ...props }) {
  return <label>{label}<input type="number" step="any" value={value ?? ''} onChange={e => onChange(e.target.value === '' ? null : Number(e.target.value))} {...props}/></label>;
}
function App() {
  const [data, setData] = useState(null), [tab, setTab] = useState('Cuadrante');
  const [result, setResult] = useState(null), [error, setError] = useState(''), [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false), [loading, setLoading] = useState(true), [draft, setDraft] = useState('');
  async function load() {
    setLoading(true); setError('');
    try { const next = await api('ejemplo'); setData(next); setDraft(pretty(next.problema)); setResult(null); setNotice('Ejemplo ficticio cargado. Revisa los datos antes de generar.'); }
    catch (e) { setError(e.message); } finally { setLoading(false); }
  }
  useEffect(() => { load(); }, []);
  function update(next) { setData(next); setDraft(pretty(next.problema)); setResult(null); setNotice('Datos modificados. Genera un nuevo cuadrante.'); setError(''); }
  function problemChange(key, value) { update({ ...data, problema: { ...data.problema, [key]: value } }); }
  async function run() {
    setBusy(true); setError(''); setNotice('Optimizando las asignaciones. Esta operación puede tardar unos minutos.'); setResult(null);
    try { const value = await api('planificar', data); setResult(value); setTab('Cuadrante'); setNotice('Planificación terminada.'); }
    catch (e) { setError(e.message); setNotice(''); } finally { setBusy(false); }
  }
  async function exportCalendar() {
    try {
      const { calendarPdf } = await import('./calendarPdf');
      calendarPdf(result, labels).save(`cuadrante-${result.horizonte.inicio}-${result.horizonte.fin}.pdf`);
    } catch {
      setError('No se pudo descargar el calendario PDF. Vuelve a intentarlo.');
    }
  }
  async function apply(text) {
    setBusy(true); setError('');
    try { const problem = JSON.parse(text); await api('validar', { ...data, problema: problem }); update({ ...data, problema: problem }); setNotice('Datos validados y aplicados.'); }
    catch (e) { setError(e.message); } finally { setBusy(false); }
  }
  const problem = data?.problema;
  const days = result?.calendario[0] ? Object.keys(result.calendario[0].dias) : [];
  const dirty = data && draft !== pretty(problem);
  return <div className="layout">
    <aside><a className="brand" href="/">✳ <span>turnia<small>GESTIÓN DE TURNOS</small></span></a><div className="service">URGENCIAS<span>Planificación de enfermería</span></div><nav aria-label="Secciones">{['Cuadrante', 'Plantilla', 'Coberturas', 'Configuración', 'Datos JSON'].map((name, i) => <button key={name} className={tab === name ? 'active' : ''} onClick={() => setTab(name)}><span>0{i + 1}</span>{name}</button>)}</nav><p className="aside-note">Planificar mejor.<br/>Cuidar mejor.</p><small>TFG · Prototipo local</small></aside>
    <main><header><span>Área de planificación <span className="muted">/ {tab}</span></span><span className="local">● Entorno local</span></header>
      <section className="heading"><div><p className="eyebrow">ORGANIZACIÓN ASISTENCIAL</p><h1>{tab === 'Cuadrante' ? 'Cada turno, en su sitio.' : tab}</h1><p className="muted">Organiza el equipo y encuentra una distribución equilibrada.</p></div><button className="primary" onClick={run} disabled={!data || busy || loading || dirty}>{busy ? 'Procesando…' : 'Generar cuadrante ↗'}</button></section>
      {error && <div className="alert error" role="alert">{error}</div>}
      <div aria-live="polite">{notice && <div className="notice">{notice}</div>}</div>
      {loading ? <p>Cargando datos del backend…</p> : !problem ? <button onClick={load}>Reintentar conexión</button> : <>
        <div className="stats"><article><span>Equipo asistencial</span><strong>{problem.enfermeros.length}<small> profesionales</small></strong></article><article><span>Cobertura solicitada</span><strong>{problem.turnos.reduce((n, t) => n + t.cobertura_minima, 0)}<small> plazas</small></strong></article><article><span>Horizonte de planificación</span><strong className="dates">{problem.inicio} <span>→</span> {problem.fin}</strong></article></div>
        {dirty && <div className="alert">Hay cambios JSON pendientes. Aplícalos o descártalos en Datos JSON antes de generar.</div>}
        <fieldset disabled={busy || loading} className="content">
        {tab === 'Cuadrante' && <section className="panel"><div className="panel-heading"><div><h2>Cuadrante del equipo</h2><p className="muted">Asignaciones por profesional y día</p></div>{result && <div className="actions"><button className="primary" onClick={exportCalendar}>Descargar calendario PDF ↓</button><button onClick={() => download('cuadrante.json', result)}>Exportar JSON ↓</button></div>}</div>
          {!result ? <div className="empty"><div className="calendar-icon">▦</div><h2>Tu próximo cuadrante empieza aquí</h2><p>Revisa la plantilla y las coberturas, ajusta las restricciones<br/>y genera una propuesta con el optimizador.</p><button onClick={() => setTab('Plantilla')}>Revisar plantilla →</button></div> : <>
            <div className={`alert ${result.factible ? 'success' : ''}`}><strong>{result.factible ? 'Solución factible' : 'No se ha encontrado una solución factible'}</strong> · {result.generaciones_ejecutadas} generaciones · {result.duracion_segundos.toFixed(2)} s{!result.factible && <p>La propuesta contiene incumplimientos. Esto no demuestra que el problema sea imposible.</p>}</div>
            <div className="table-wrap"><table><thead><tr><th>Profesional</th>{days.map(day => <th key={day}>{new Date(day + 'T12:00:00').toLocaleDateString('es-ES', { weekday: 'short', day: 'numeric', month: 'short' })}</th>)}</tr></thead><tbody>{result.calendario.map(person => <tr key={person.enfermero_id}><th>{person.nombre}<small>{person.enfermero_id}</small></th>{days.map(day => <td key={day}>{person.dias[day].map((shift, i) => <span key={i} className={`shift ${shift}`} title={labels[shift]}>{shift}</span>)}</td>)}</tr>)}</tbody></table></div>
            <div className="legend">{Object.entries(labels).map(([key, label]) => <span key={key}><b className={`shift ${key}`}>{key}</b>{label}</span>)}</div><p className="muted">S indica continuación de un turno anterior; D indica que no hay turno. Consulta las ausencias en los datos de entrada.</p>
            <h3>Diagnóstico</h3>{result.evaluacion.incumplimientos.length === 0 ? <p>Sin incumplimientos duros en los datos suministrados.</p> : <ul className="issues">{result.evaluacion.incumplimientos.map((item, i) => <li key={i}><strong>{item.codigo}</strong> · {item.detalle}{item.enfermero_id && ` (${item.enfermero_id})`}</li>)}</ul>}
            <div className="metrics">{Object.entries(result.evaluacion.desglose_blandas).map(([key, value]) => <div key={key}><span>{title(key)}</span><strong>{value.toFixed(2)}</strong></div>)}</div>
            <details><summary>Evolución del optimizador · coste blando {result.evaluacion.penalizacion_blanda.toFixed(2)}</summary><div className="table-wrap"><table><thead><tr><th>Generación</th><th>Incumplimientos</th><th>Coste blando</th></tr></thead><tbody>{result.evolucion.map(row => <tr key={row.generacion}><td>{row.generacion}</td><td>{row.incumplimientos_duros}</td><td>{row.penalizacion_blanda.toFixed(2)}</td></tr>)}</tbody></table></div></details>
          </>}
        </section>}
        {tab === 'Plantilla' && <section className="panel"><div className="panel-heading"><div><h2>Profesionales</h2><p className="muted">Edita nombres y jornada. Los límites horarios son máximos efectivos.</p></div><button onClick={() => problemChange('enfermeros', [...problem.enfermeros, { id: crypto.randomUUID(), nombre: 'Nuevo profesional', contrato: { fraccion_jornada: 1 }, competencias: [], ausencias: [], preferencias: [] }])}>+ Añadir profesional</button></div><div className="people">{problem.enfermeros.map((person, index) => <article className="person" key={person.id}><div className="avatar">{person.nombre.slice(0, 2).toUpperCase()}</div><div className="person-fields"><label>Nombre<input value={person.nombre} onChange={e => problemChange('enfermeros', problem.enfermeros.map((p, i) => i === index ? { ...p, nombre: e.target.value } : p))}/></label><small>{person.id}</small><div className="fields">{['fraccion_jornada', 'max_horas_semanales', 'max_horas_mensuales', 'max_horas_anuales', 'max_turnos_periodo'].map(key => <NumberField key={key} label={title(key)} value={person.contrato?.[key]} min="0" onChange={value => problemChange('enfermeros', problem.enfermeros.map((p, i) => i === index ? { ...p, contrato: { ...p.contrato, [key]: value } } : p))}/>)}</div><p className="muted">{person.ausencias?.length || 0} ausencias · {person.preferencias?.length || 0} preferencias · {person.competencias?.join(', ') || 'Sin competencias'}</p><Disponibilidad persona={person} inicio={problem.inicio} editar={campos => problemChange('enfermeros', problem.enfermeros.map(p => p.id === person.id ? { ...p, ...campos } : p))}/> <button className="danger" onClick={() => problemChange('enfermeros', problem.enfermeros.filter((_, i) => i !== index))}>Eliminar</button></div></article>)}</div></section>}
        {tab === 'Coberturas' && <section className="panel"><h2>Coberturas por turno</h2><p className="muted">Añade turnos o modifica horarios y competencias desde Datos JSON.</p><div className="fields">{['inicio', 'fin'].map(key => <label key={key}>{title(key)}<input type="date" value={problem[key]} onChange={e => problemChange(key, e.target.value)}/></label>)}</div><div className="table-wrap"><table><thead><tr><th>Fecha</th><th>Turno</th><th>Inicio</th><th>Horas</th><th>Plazas</th><th>Festivo</th></tr></thead><tbody>{problem.turnos.map((shift, index) => <tr key={shift.id}><td>{shift.fecha}</td><td><span className={`shift ${shift.tipo}`}>{shift.tipo}</span></td><td>{shift.hora_inicio}</td><td>{shift.duracion_horas}</td><td><input aria-label={`Plazas ${shift.id}`} type="number" min="0" step="1" value={shift.cobertura_minima} onChange={e => problemChange('turnos', problem.turnos.map((t, i) => i === index ? { ...t, cobertura_minima: Number(e.target.value) } : t))}/></td><td><input aria-label={`Festivo ${shift.id}`} type="checkbox" checked={shift.festivo || false} onChange={e => problemChange('turnos', problem.turnos.map((t, i) => i === index ? { ...t, festivo: e.target.checked } : t))}/></td></tr>)}</tbody></table></div></section>}
        {tab === 'Configuración' && <section className="panel"><h2>Políticas del centro</h2><div className="fields">{Object.entries(problem.restricciones || {}).map(([key, value]) => <NumberField key={key} label={title(key)} min="0" value={value} onChange={n => problemChange('restricciones', { ...problem.restricciones, [key]: n })}/>)}</div><h2>Optimización</h2><div className="fields">{Object.entries(data.configuracion).map(([key, value]) => <NumberField key={key} label={title(key)} value={value} onChange={n => update({ ...data, configuracion: { ...data.configuracion, [key]: n } })}/>)}</div><p className="muted">La semilla permite reproducir los resultados. Máximos locales: población 100 y generaciones 200.</p></section>}
        {tab === 'Datos JSON' && <section className="panel"><h2>Datos completos de planificación</h2><p className="muted">Edita plantilla, turnos, ausencias, preferencias, restricciones e historial. La entrada se valida antes de aplicarse.</p><div className="actions"><label className="file-button">Importar JSON<input type="file" accept=".json,application/json" onChange={async e => { const file = e.target.files[0]; if (file) { try { await apply(await file.text()); } catch (err) { setError(err.message); } } e.target.value = ''; }}/></label><button onClick={() => download('planificacion.json', problem)}>Exportar entrada ↓</button><button onClick={load}>Cargar ejemplo</button></div><label>Problema en formato JSON<textarea spellCheck="false" value={draft} onChange={e => setDraft(e.target.value)}/></label><div className="actions"><button className="primary" onClick={() => apply(draft)}>Validar y aplicar</button><button disabled={!dirty} onClick={() => setDraft(pretty(problem))}>Descartar cambios JSON</button></div></section>}
        </fieldset><footer>Datos de demostración · Las políticas deben validarse con el centro. Los cambios permanecen en esta sesión; exporta la entrada para conservarlos.</footer>
      </>}
    </main>
  </div>;
}
createRoot(document.getElementById('root')).render(<App/>);
