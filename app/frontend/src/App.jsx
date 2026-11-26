import React, { useEffect, useState } from 'react';
import { recuperarEscenario } from './features/datos/escenarios';
import { ConfiguracionPage } from './pages/ConfiguracionPage';
import { CuadrantePage } from './pages/CuadrantePage';
import { DatosJsonPage } from './pages/DatosJsonPage';
import { PlantillaPage } from './pages/PlantillaPage';
import { TurnosPage } from './pages/TurnosPage';
import { api } from './shared/api';
import { pretty } from './shared/json';

const DIA_MS = 86_400_000;
const parametrosAnuales = { tam_poblacion: 3, generaciones: 1, elitismo: 1, semilla: 42 };
export function App() {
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
        <div className="stats"><article><span>Equipo asistencial</span><strong>{problem.enfermeros.length}<small> profesionales</small></strong></article><article><span>Cobertura solicitada</span><strong>{problem.turnos.reduce((n, t) => n + (t.cobertura_minima ?? 1), 0)}<small> plazas</small></strong></article><article><span>Horizonte de planificación</span><strong className="dates">{problem.inicio} <span>→</span> {problem.fin}</strong></article></div>
        {dirty && <div className="alert">Hay cambios JSON pendientes. Aplícalos o descártalos en Datos JSON antes de generar.</div>}
        <fieldset aria-label={tab} disabled={busy || loading || (dirty && tab !== 'Datos JSON')} className="content">
          {tab === 'Cuadrante' && <CuadrantePage result={result} weekIndex={weekIndex}
            setWeekIndex={setWeekIndex} setError={setError} onReviewTeam={() => setTab('Plantilla')}/>}
          {tab === 'Plantilla' && <PlantillaPage problem={problem} problemChange={problemChange}/>}
          {['Coberturas','Historial'].includes(tab) && <TurnosPage key={tab} problema={problem} historial={tab === 'Historial'} cambiar={problemChange}/>}
          {tab === 'Configuración' && <ConfiguracionPage data={data} problem={problem}
            problemChange={problemChange} limite={limite} setLimite={setLimite} update={update}/>}
          {tab === 'Datos JSON' && <DatosJsonPage problem={problem} draft={draft} setDraft={setDraft}
            dirty={dirty} apply={apply} setError={setError} load={load}/>}
        </fieldset><footer>Datos de demostración · Las políticas deben validarse con el centro. Los cambios permanecen en esta sesión; exporta la entrada para conservarlos.</footer>
      </>}
    </main>
  </div>;
}
