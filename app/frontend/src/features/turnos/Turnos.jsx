import React from 'react';
import { Competencias, Lista } from '../../shared/ui/formularios';

const tipos = { M: 'Mañana', T: 'Tarde', N: 'Noche', G12: 'Guardia de 12 horas', G24: 'Guardia de 24 horas' };

function nuevoTurno(fecha) {
  return { id: crypto.randomUUID(), fecha, tipo: 'M', hora_inicio: '08:00', duracion_horas: 7, cobertura_minima: 1 };
}

function diaPrevio(fecha) {
  const dia = new Date(fecha + 'T12:00:00Z');
  if (Number.isNaN(dia.getTime())) return '';
  dia.setUTCDate(dia.getUTCDate() - 1);
  return dia.toISOString().slice(0, 10);
}

function CamposTurno({ turno, cambiar, min, max }) {
  const guardia = turno.tipo === 'G12' || turno.tipo === 'G24';
  function cambiarTipo(tipo) {
    const campos = { tipo };
    if (tipo === 'G12' || tipo === 'G24') campos.duracion_horas = Number(tipo.slice(1));
    cambiar(campos);
  }
  return <>
    <div className="fields">
      <label>Fecha del turno<input required type="date" min={min} max={max} value={turno.fecha} onChange={e => cambiar({ fecha: e.target.value })}/></label>
      <label>Tipo de turno<select value={turno.tipo} onChange={e => cambiarTipo(e.target.value)}>
        {Object.entries(tipos).map(([k,v]) => <option key={k} value={k}>{v}</option>)}
      </select></label>
      <label>Hora de inicio<input required type="time" step="any" value={turno.hora_inicio} onChange={e => cambiar({ hora_inicio: e.target.value })}/></label>
      <label>Duración en horas<input required type="number" min="0.000001" max="24" step="any" readOnly={guardia} value={turno.duracion_horas} onChange={e => cambiar({ duracion_horas: Number(e.target.value) })}/></label>
      <label>Plazas que cubrir<input required type="number" min="0" value={turno.cobertura_minima ?? 1} onChange={e => cambiar({ cobertura_minima: Number(e.target.value) })}/></label>
      <label><input type="checkbox" checked={turno.festivo ?? false} onChange={e => cambiar({ festivo: e.target.checked })}/> Festivo</label>
      <label><input type="checkbox" disabled={turno.tipo === 'N'} checked={turno.tipo === 'N' || !!turno.cuenta_como_noche} onChange={e => cambiar({ cuenta_como_noche: e.target.checked })}/> Cuenta como noche</label>
    </div>
    <h3>Competencias necesarias</h3>
    <Competencias items={turno.competencias_requeridas} onChange={competencias_requeridas => cambiar({ competencias_requeridas })}/>
  </>;
}

export function Turnos({ problema, historial, cambiar }) {
  const previo = diaPrevio(problema.inicio);
  return <section className="panel"><h2>{historial ? 'Trabajo anterior al horizonte' : 'Coberturas por turno'}</h2>
    {historial ? <p>Introduce turnos anteriores para tener en cuenta las horas y los descansos de cada profesional.</p> :
      <fieldset><legend>Periodo de planificación</legend><div className="fields">
        {['inicio','fin'].map(k => <label key={k}>{k === 'inicio' ? 'Primer día' : 'Último día'}<input type="date" required value={problema[k]} onChange={e => cambiar(k,e.target.value)}/></label>)}
      </div></fieldset>}
    {historial && !problema.enfermeros.length && <p>Añade un profesional en Plantilla para registrar su historial.</p>}
    <Lista altaAlInicio={!historial} nombre={historial ? 'Asignación anterior' : 'Turno'} items={historial ? problema.historial : problema.turnos}
      disabled={historial && !problema.enfermeros.length}
      crear={() => historial ? { enfermero_id: problema.enfermeros[0].id, turno: nuevoTurno(previo) } : nuevoTurno(problema.inicio)}
      onChange={filas => cambiar(historial ? 'historial' : 'turnos', filas)}>
      {(fila, editar) => {
        const turno = historial ? fila.turno : fila;
        return <details><summary>{turno.fecha} · {tipos[turno.tipo]} · {turno.hora_inicio} · {turno.cobertura_minima ?? 1} plazas</summary>
          {historial && <label>Profesional<select value={fila.enfermero_id} onChange={e => editar({ enfermero_id: e.target.value })}>
            {problema.enfermeros.map(p => <option key={p.id} value={p.id}>{p.nombre} ({p.id})</option>)}
          </select></label>}
          <CamposTurno turno={turno} min={historial ? undefined : problema.inicio} max={historial ? previo : problema.fin}
            cambiar={campos => editar(historial ? { turno: { ...turno, ...campos } } : campos)}/>
        </details>;
      }}
    </Lista>
  </section>;
}
