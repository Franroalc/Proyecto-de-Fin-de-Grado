import React from 'react';
import { Competencias } from '../../shared/ui/formularios';

export const tipos = { M: 'Mañana', T: 'Tarde', N: 'Noche', G12: 'Guardia de 12 horas', G24: 'Guardia de 24 horas' };

export function CamposTurno({ turno, cambiar, min, max }) {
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
