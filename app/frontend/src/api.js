export async function api(path, data) {
  let response;
  try {
    response = await fetch(`/api/${path}`, data === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
  } catch { throw new Error('No se puede conectar con el backend. Comprueba que el servidor está iniciado.'); }
  const body = await response.json().catch(() => { throw new Error('El servidor devolvió una respuesta inesperada.'); });
  if (!response.ok) throw new Error(body.error || `Error del servidor (${response.status})`);
  return body;
}
