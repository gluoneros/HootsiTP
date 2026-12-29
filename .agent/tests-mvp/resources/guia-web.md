# Web
Si el repo tiene instalada `testdino-hq/playwright-skill`, lee solo sus guías de `core` y `qa` que necesites
(instalar: `npx skills add testdino-hq/playwright-skill/core`, con permiso del usuario). Si no, aplica esto:
- Selectores: `getByRole`, `getByLabel`, `getByText`; `getByTestId` como último recurso. No CSS ni XPath.
- Nunca `waitForTimeout`: usa aserciones que reintentan (`await expect(locator).toBeVisible()`) o `waitForURL`.
- Cada prueba crea sus datos y no depende del orden. `baseURL` en la configuración.
- Simula servicios de terceros, nunca tu propia aplicación.
- API sin navegador: usa `request` o el cliente de pruebas del framework.
- Lógica de negocio: pruebas unitarias rápidas; E2E solo para los flujos de las historias.
