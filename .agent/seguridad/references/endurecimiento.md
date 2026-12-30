# Endurecimiento
Guía completa: `security-and-hardening` de addyosmani/agent-skills (`npx skills add addyosmani/agent-skills`, con permiso).
Lista mínima:
- Validar en el límite con un esquema; consultas parametrizadas; sin `eval` ni shell con datos de usuario.
- Autorización por recurso en cada operación, no solo autenticación.
- Secretos fuera del repo y de los logs; errores genéricos hacia fuera.
- Rutas: resolver enlaces simbólicos y exigir una raíz permitida antes de leer, mover o borrar.
- URLs del usuario: lista de destinos permitidos (SSRF).
- Límites de tamaño, tiempo y frecuencia.
- Dependencias fijadas con lockfile; revisar scripts de instalación.
- LLM y agentes: la salida del modelo no es de fiar; permisos mínimos por tool y confirmación de acciones destructivas.
- Datos personales: guardar lo imprescindible y saber borrarlo.
