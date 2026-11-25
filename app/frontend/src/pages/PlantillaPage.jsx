import React from 'react';
import { Disponibilidad } from '../features/plantilla/Disponibilidad';
import { NumberField } from '../shared/ui/NumberField';

export function PlantillaPage({ problem, problemChange }) {
  return <section className="panel">
    <div className="panel-heading">
      <div>
        <h2>Profesionales</h2>
        <p className="muted">Indica la jornada de cada profesional. Deja en blanco los máximos que no quieras aplicar.</p>
      </div>
      <button onClick={() => problemChange('enfermeros', [...problem.enfermeros, {
        id: crypto.randomUUID(), nombre: 'Nuevo profesional', contrato: { fraccion_jornada: 1 },
        competencias: [], ausencias: [], preferencias: [],
      }])}>+ Añadir profesional</button>
    </div>
    <div className="people">
      {problem.enfermeros.map((person, index) => <article className="person" key={person.id}>
        <div className="avatar">{person.nombre.slice(0, 2).toUpperCase()}</div>
        <div className="person-fields">
          <label>Nombre<input value={person.nombre}
            onChange={e => problemChange('enfermeros', problem.enfermeros.map((p, i) =>
              i === index ? { ...p, nombre: e.target.value } : p))}/></label>
          <small>{person.id}</small>
          <div className="fields">
            {['fraccion_jornada', 'max_horas_semanales', 'max_horas_mensuales', 'max_horas_anuales', 'max_turnos_periodo'].map(key =>
              <NumberField key={key} campo={key} value={person.contrato?.[key] ?? (key === 'fraccion_jornada' ? 1 : null)}
                min="0" onChange={value => problemChange('enfermeros', problem.enfermeros.map((p, i) =>
                  i === index ? { ...p, contrato: { ...p.contrato, [key]: value } } : p))}/>
            )}
          </div>
          <p className="muted">{person.ausencias?.length || 0} ausencias · {person.preferencias?.length || 0} preferencias · {person.competencias?.join(', ') || 'Sin competencias'}</p>
          <Disponibilidad persona={person} inicio={problem.inicio}
            editar={campos => problemChange('enfermeros', problem.enfermeros.map(p =>
              p.id === person.id ? { ...p, ...campos } : p))}/>{' '}
          <button className="danger" disabled={problem.historial?.some(a => a.enfermero_id === person.id)}
            onClick={() => problemChange('enfermeros', problem.enfermeros.filter((_, i) => i !== index))}>Eliminar</button>
          {problem.historial?.some(a => a.enfermero_id === person.id) && <p>Retira primero sus asignaciones en Historial para eliminar este profesional.</p>}
        </div>
      </article>)}
    </div>
  </section>;
}
