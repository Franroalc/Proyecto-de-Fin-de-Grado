import React, { useId } from 'react';

export function CampoConAyuda({ titulo, ayuda, children }) {
  const id = useId();
  const descripcion = id + '-ayuda';
  return <div className="campo-con-ayuda">
    <div className="rotulo-campo">
      <label htmlFor={id}>{titulo}</label>
      <button type="button" className="boton-ayuda" popoverTarget={descripcion}
        aria-label={'Ayuda sobre ' + titulo}>?</button>
    </div>
    {React.cloneElement(children, { id, 'aria-describedby': descripcion })}
    <p id={descripcion} popover="auto" className="ayuda-campo">{ayuda}</p>
  </div>;
}
