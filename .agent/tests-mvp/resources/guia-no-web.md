# No web
| Tipo | De extremo a extremo |
|---|---|
| API o servicio | peticiones reales contra una base de datos temporal |
| CLI | ejecutar el binario; comprobar salida, código de salida y archivos en una carpeta temporal |
| TUI | ratatui `TestBackend` o Textual `Pilot`: enviar teclas y comprobar lo dibujado |
| Escritorio | Playwright para Electron; en otros, probar la capa de comandos y listar pasos manuales |
| Librería | usar solo la API pública, con ejemplos de las historias |
| Agentes o MCP | llamar las tools reales, simular el modelo; permisos, rutas fuera de lugar y acciones destructivas |
En Rust, las pruebas van en `tests/`; no edites módulos de `src/`.
Siempre: entrada vacía, inválida y enorme; fallo de un servicio externo; repetir la misma operación; permisos.
