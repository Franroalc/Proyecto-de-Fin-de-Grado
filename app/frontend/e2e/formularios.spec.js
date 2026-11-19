import { test, expect } from '@playwright/test';

test('edita disponibilidad, cobertura e historial y valida los datos resultantes', async ({ page, request }) => {
  await page.goto('/');
  const boton = name => page.getByRole('button', { name });
  await boton('Revisar plantilla →').click();
  const persona = page.locator('.person').first();
  await persona.locator('summary').focus();
  await page.keyboard.press('Enter');
  await persona.getByRole('button', { name: 'Añadir preferencia' }).click();
  await expect(persona.getByLabel('Fecha preferida')).toBeFocused();
  await persona.getByLabel('Tipo preferido').selectOption('N');
  await persona.getByRole('button', { name: 'Añadir competencia' }).click();
  await page.keyboard.type('triaje');
  await persona.getByRole('button', { name: 'Añadir ausencia' }).click();
  await persona.getByLabel('Motivo').last().selectOption('permiso');
  await boton(/Coberturas/).click();
  await boton('Añadir turno').click();
  const nuevo = page.getByRole('group', { name: 'Turno 22', exact: true });
  await nuevo.getByLabel('Tipo de turno').selectOption('G12');
  await expect(nuevo.getByLabel('Duración en horas')).toHaveValue('12');
  await boton(/Historial/).click();
  await boton('Añadir asignación anterior').click();
  await page.getByLabel('Fecha del turno').fill('2026-09-14');
  await boton(/Generar cuadrante/).click();
  await expect(page.getByLabel('Fecha del turno')).toBeFocused();
  await page.getByLabel('Fecha del turno').fill('2026-09-13');
  await boton(/Datos JSON/).click();
  const problema = JSON.parse(await page.getByRole('textbox').inputValue());
  expect(problema.enfermeros[0].competencias).toContain('triaje');
  expect(problema.enfermeros[0].preferencias.at(-1).tipo).toBe('N');
  expect(problema.enfermeros[0].ausencias.at(-1).motivo).toBe('permiso');
  expect(problema.historial[0].turno.fecha).toBe('2026-09-13');
  expect(problema.turnos.at(-1).tipo).toBe('G12');
  expect((await request.post('/api/validar', { data: { problema } })).ok()).toBeTruthy();
});

test('muestra el título y la ayuda del tiempo máximo con el mismo control que los demás ajustes', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: /Configuración/ }).click();
  await expect(page.getByRole('heading', { name: 'Optimización' })).toBeVisible();
  await expect(page.getByText('Tiempo máximo (s)', { exact: true })).toBeVisible();
  await expect(page.getByRole('spinbutton', { name: 'Tiempo máximo (s)' })).toHaveValue('300');
  await page.getByRole('button', { name: 'Ayuda sobre Tiempo máximo (s)' }).click();
  await expect(page.getByText(/Elige entre 1 y 3600 segundos/)).toBeVisible();
});
