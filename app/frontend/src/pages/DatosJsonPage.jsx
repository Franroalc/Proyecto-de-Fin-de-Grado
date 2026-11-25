import React from 'react';
import { download, pretty } from '../shared/json';

export function DatosJsonPage({ problem, draft, setDraft, dirty, apply, setError, load }) {
  return <section className="panel">
    <h2>Datos completos de planificación</h2>
    <p className="muted">Edita plantilla, turnos, ausencias, preferencias, restricciones e historial. Usa Exportar entrada para guardar los datos del problema e Importar JSON para volver a abrirlos.</p>
    <div className="actions">
      <label className="file-button">Importar JSON
        <input type="file" accept=".json,application/json" onChange={async e => {
          const file = e.target.files[0];
          if (file) {
            try { await apply(await file.text(), true); }
            catch (err) { setError(err.message); }
          }
          e.target.value = '';
        }}/>
      </label>
      <button onClick={() => download('planificacion.json', problem)}>Exportar entrada ↓</button>
      <button onClick={load}>Cargar ejemplo</button>
    </div>
    <label>Datos del problema<textarea spellCheck="false" value={draft} onChange={e => setDraft(e.target.value)}/></label>
    <div className="actions">
      <button className="primary" onClick={() => apply(draft)}>Validar y aplicar</button>
      <button disabled={!dirty} onClick={() => setDraft(pretty(problem))}>Descartar cambios JSON</button>
    </div>
  </section>;
}
