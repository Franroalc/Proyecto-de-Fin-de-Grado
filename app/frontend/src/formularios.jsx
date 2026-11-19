import React from 'react';

export function Lista({ items = [], onChange, crear, nombre, children, disabled = false }) {
  return <section>
    {items.map((item, index) => <fieldset key={item.id ?? index}>
      <legend>{nombre} {index + 1}</legend>
      {children(item, cambios => onChange(items.map((actual, i) =>
        i === index ? { ...actual, ...cambios } : actual)))}
      <button onClick={() => onChange(items.filter((_, i) => i !== index))}>Quitar {nombre.toLowerCase()}</button>
    </fieldset>)}
    <button disabled={disabled} onClick={() => onChange([...items, crear()])}>Añadir {nombre.toLowerCase()}</button>
  </section>;
}

export function Competencias({ items = [], onChange }) {
  return <Lista nombre="Competencia" items={items.map(texto => ({ texto }))} crear={() => ({ texto: '' })}
    onChange={filas => onChange(filas.map(f => f.texto))}>
    {(fila, editar) => <label>Competencia<input value={fila.texto} onChange={e => editar({ texto: e.target.value })}/></label>}
  </Lista>;
}

export function Disponibilidad({ persona, inicio, editar }) {
  return <details><summary>Ausencias, preferencias y competencias</summary>
    <Competencias items={persona.competencias} onChange={competencias => editar({ competencias })}/>
    <Lista nombre="Ausencia" items={persona.ausencias} crear={() => ({ inicio, fin: inicio, motivo: 'no_disponible' })}
      onChange={ausencias => editar({ ausencias })}>
      {(a, cambiar) => <div className="fields">
        <label>Desde<input type="date" value={a.inicio} onChange={e => cambiar({ inicio: e.target.value })}/></label>
        <label>Hasta<input type="date" min={a.inicio} value={a.fin} onChange={e => cambiar({ fin: e.target.value })}/></label>
        <label>Motivo<select value={a.motivo ?? 'no_disponible'} onChange={e => cambiar({ motivo: e.target.value })}>
          {['no_disponible', 'vacaciones', 'permiso', 'baja'].map(m => <option key={m} value={m}>{m.replace('_', ' ')}</option>)}
        </select></label>
      </div>}
    </Lista>
    <Lista nombre="Preferencia" items={persona.preferencias} crear={() => ({ fecha: inicio, tipo: 'D', peso: 1 })}
      onChange={preferencias => editar({ preferencias })}>
      {(p, cambiar) => <div className="fields">
        <label>Fecha preferida<input type="date" value={p.fecha} onChange={e => cambiar({ fecha: e.target.value })}/></label>
        <label>Tipo preferido<select value={p.tipo} onChange={e => cambiar({ tipo: e.target.value })}>
          {['M','T','N','G12','G24','S','D'].map(t => <option key={t}>{t}</option>)}
        </select></label>
        <label>Peso<input type="number" min="0" step="any" value={p.peso ?? 1} onChange={e => cambiar({ peso: Number(e.target.value) })}/></label>
      </div>}
    </Lista>
  </details>;
}
