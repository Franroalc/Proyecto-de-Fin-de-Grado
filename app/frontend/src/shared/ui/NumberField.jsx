import React from 'react';
import { nombres, titulosCortos } from '../etiquetas';
import { CampoConAyuda } from './CampoConAyuda';

export function NumberField({ campo, value, onChange, ...props }) {
  return <CampoConAyuda titulo={titulosCortos[campo]} ayuda={nombres[campo]}><input type="number" step="any" value={value ?? ''} onChange={e => onChange(e.target.value === '' ? null : Number(e.target.value))} {...props}/></CampoConAyuda>;
}
