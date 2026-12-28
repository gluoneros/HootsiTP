# Arquitectura: <proyecto>
Modo: <nuevo|existente> · Estado: borrador · Fecha: <AAAA-MM-DD>

## Resumen
Qué hace y cómo está organizado, en 5 líneas como máximo.

## Componentes
| Componente | Responsabilidad | Ubicación | Depende de | Marca |
|---|---|---|---|---|
| API | Recibe peticiones | src/api | Servicio | [verificado: src/api/main.py:12] |

## Diagrama
```mermaid
flowchart LR
  U[Usuario] --> A[API] --> D[(Base de datos)]
```

## Flujos
Por cada flujo Must: pasos, componentes que intervienen y qué pasa si falla.

## Datos
Qué se guarda, dónde, quién lo escribe y sensibilidad.

## Interfaces
Endpoints, comandos o pantallas reales. Enlaza la spec en vez de copiarla.

## Límites de confianza
Qué entradas no son de fiar, dónde se validan y dónde viven los secretos (nunca sus valores).

## Decisiones
### ADR-001: <título> (propuesta | aceptada | reemplazada)
Contexto, decisión, alternativas y consecuencias.

## Dudas
- Lo que no pudiste confirmar. Si no hay, "Ninguna".
