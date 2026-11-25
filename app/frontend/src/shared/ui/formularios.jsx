import React, { useLayoutEffect, useRef } from 'react';

export function Lista({ items = [], onChange, crear, nombre, children, disabled = false, altaAlInicio = false }) {
  const grupo = useRef(null);
  const pendiente = useRef(null);
  useLayoutEffect(() => {
    if (pendiente.current === null) return;
    const fila = grupo.current.querySelectorAll(':scope > fieldset')[pendiente.current];
    const detalle = fila?.querySelector('details');
    if (detalle) detalle.open = true;
    (fila?.querySelector('input,select,button') ?? grupo.current.querySelector(':scope > button')).focus();
    pendiente.current = null;
  }, [items]);
  const alta = <button disabled={disabled} onClick={() => { pendiente.current = items.length; onChange([...items, crear()]); }}>Añadir {nombre.toLowerCase()}</button>;
  return <section ref={grupo}>
    {altaAlInicio && alta}
    {items.map((item, index) => <fieldset key={item.id ?? index}>
      <legend>{nombre} {index + 1}</legend>
      {children(item, cambios => onChange(items.map((actual, i) =>
        i === index ? { ...actual, ...cambios } : actual)))}
      <button onClick={() => { pendiente.current = index; onChange(items.filter((_, i) => i !== index)); }}>Quitar {nombre.toLowerCase()}</button>
    </fieldset>)}
    {!altaAlInicio && alta}
  </section>;
}

export function Competencias({ items = [], onChange }) {
  return <Lista nombre="Competencia" items={items.map(texto => ({ texto }))} crear={() => ({ texto: '' })}
    onChange={filas => onChange(filas.map(f => f.texto))}>
    {(fila, editar) => <label>Competencia<input required value={fila.texto} onChange={e => editar({ texto: e.target.value })}/></label>}
  </Lista>;
}
