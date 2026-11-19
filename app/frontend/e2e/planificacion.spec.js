import { expect, test } from '@playwright/test';
import { readFile } from 'node:fs/promises';

test('edita la plantilla, genera el cuadrante y descarga JSON y PDF', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Revisar plantilla' }).click();
  await page.getByLabel('Nombre', { exact: true }).first().fill('Profesional de prueba');
  await page.getByRole('button', { name: /Generar cuadrante/ }).click();
  await expect(page.getByText('Solución factible', { exact: true })).toBeVisible({ timeout: 25000 });
  await expect(page.getByRole('rowheader', { name: /Profesional de prueba/ })).toBeVisible();
  for (const formato of ['JSON', 'PDF']) {
    const descarga = page.waitForEvent('download');
    await page.getByRole('button', { name: new RegExp(formato === 'JSON' ? 'Exportar JSON' : 'Descargar calendario PDF') }).click();
    const archivo = await readFile(await (await descarga).path());
    if (formato === 'JSON') {
      expect(JSON.parse(archivo).calendario[0].nombre).toBe('Profesional de prueba');
    } else {
      expect(archivo.subarray(0, 5).toString()).toBe('%PDF-');
    }
  }
  await page.getByRole('button', { name: /Datos JSON/ }).click();
  const descarga = page.waitForEvent('download');
  await page.getByRole('button', { name: /Exportar entrada/ }).click();
  const archivo = JSON.parse(await readFile(await (await descarga).path()));
  expect(archivo.enfermeros[0].nombre).toBe('Profesional de prueba');
  await page.reload();
  await page.getByRole('button', { name: /Datos JSON/ }).click();
  const importar = contenido => page.getByLabel('Importar JSON').setInputFiles({
    name: 'escenario.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(contenido)),
  });
  await importar({ formato: 'turnia.escenario', version: 99 });
  await expect(page.getByRole('alert')).toContainText('incompatible');
  await importar(archivo);
  await expect(page.getByText('Datos validados y aplicados.')).toBeVisible();
  expect(JSON.parse(await page.getByRole('textbox').inputValue())).toEqual(archivo);
});

test('recupera una entrada inválida e importa una plantilla sin cobertura', async ({ page, request }) => {
  await page.goto('/');
  await page.getByRole('button', { name: /Datos JSON/ }).click();
  await page.getByRole('textbox').fill('{');
  await page.getByRole('button', { name: /Validar y aplicar/ }).click();
  await expect(page.getByRole('alert')).toBeVisible();
  await expect(page.getByRole('button', { name: /Generar cuadrante/ })).toBeDisabled();
  const { problema } = await (await request.get('/api/ejemplo')).json();
  problema.enfermeros = [];
  await page.getByLabel('Importar JSON').setInputFiles({
    name: 'sin-plantilla.json', mimeType: 'application/json',
    buffer: Buffer.from(JSON.stringify(problema)),
  });
  await page.getByRole('button', { name: /Generar cuadrante/ }).click();
  await expect(page.getByText('No se ha encontrado una solución factible', { exact: true })).toBeVisible();
  await expect(page.locator('.issues li')).toHaveCount(21);
});
