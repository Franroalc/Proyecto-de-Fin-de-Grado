import React from 'react';
import { CamposTurno, tipos } from '../features/turnos/CamposTurno';
import { Lista } from '../shared/ui/formularios';

function nuevoTurno(fecha) {
  return { id: crypto.randomUUID(), fecha, tipo: 'M', hora_inicio: '08:00', duracion_horas: 7, cobertura_minima: 1 };
}

function diaPrevio(fecha) {
  const dia = new Date(fecha + 'T12:00:00Z');
  if (Number.isNaN(dia.getTime())) return '';
  dia.setUTCDate(dia.getUTCDate() - 1);
  return dia.toISOString().slice(0, 10);
}

export function TurnosPage({ problema, historial, cambiar }) {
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
