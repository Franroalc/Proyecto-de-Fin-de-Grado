import { api } from './api';

export function crearEscenario(datos, limite, resultado) {
  const ejecucion = resultado && {
    genes: resultado.asignaciones.map(plaza => plaza.enfermero_id),
    evolucion: resultado.evolucion,
    duracion_segundos: resultado.duracion_segundos,
  };
  return { formato: 'turnia.escenario', version: 1, ...datos, limite_segundos: limite, ejecucion };
}

export async function recuperarEscenario(archivo) {
  if (archivo.formato !== 'turnia.escenario' || archivo.version !== 1) {
    throw new Error('Formato o versión de escenario incompatible.');
  }
  const { problema, configuracion, limite_segundos, ejecucion } = archivo;
  if (!Number.isInteger(limite_segundos) || limite_segundos < 1 || limite_segundos > 3600 ||
      !configuracion || typeof configuracion !== 'object' || !Object.hasOwn(archivo, 'ejecucion')) {
    throw new Error('El escenario contiene ajustes incompletos o un límite de tiempo inválido.');
  }
  const verificado = await api('recuperar', { problema, configuracion, ejecucion });
  return { datos: { problema, configuracion: verificado.configuracion }, limite: limite_segundos, resultado: verificado.resultado };
}
