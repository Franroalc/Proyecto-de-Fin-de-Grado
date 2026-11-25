import React from 'react';
import { reglasIniciales } from '../shared/etiquetas';
import { NumberField } from '../shared/ui/NumberField';

export function ConfiguracionPage({ data, problem, problemChange, limite, setLimite, update }) {
  return <section className="panel">
    <h2>Políticas del centro</h2>
    <div className="fields">
      {Object.entries({ ...reglasIniciales, ...problem.restricciones }).map(([key, value]) =>
        <NumberField key={key} campo={key} min="0" value={value}
          onChange={n => problemChange('restricciones', { ...problem.restricciones, [key]: n })}/>
      )}
    </div>
    <h2>Optimización</h2>
    <div className="fields">
      <NumberField campo="limite_segundos" min="1" max="3600" step="1" required value={limite} onChange={setLimite}/>
      <label>Reparación<select value={data.configuracion.reparacion ?? 'adaptativa'}
        onChange={e => update({ ...data, configuracion: { ...data.configuracion, reparacion: e.target.value } })}>
        <option value="adaptativa">Adaptativa</option><option value="mrv">Primero las plazas con menos candidatos</option>
        <option value="aleatoria">Orden aleatorio (fase 2)</option>
      </select></label>
      {Object.entries(data.configuracion).filter(([key]) => key !== 'reparacion').map(([key, value]) =>
        <NumberField key={key} campo={key} value={value}
          onChange={n => update({ ...data, configuracion: { ...data.configuracion, [key]: n } })}/>
      )}
    </div>
    <p className="muted">La semilla permite reproducir los resultados. Máximos locales: población 100 y generaciones 200.</p>
  </section>;
}
