# Spec: API de preferencias (ejemplo ficticio)
Estado: borrador · Fecha: 2026-01-10

## 1. Contexto
Los usuarios de una app web pierden el tema e idioma al cambiar de dispositivo porque se guardan solo en el navegador.
Trabajo a resolver: Cuando entro desde otro equipo, quiero ver mis ajustes para no configurarlos otra vez.

## 2. Objetivos
- OBJ-1: el 100% de los ajustes guardados aparece en una sesión nueva (prueba de extremo a extremo).

**No objetivos:** ajustes compartidos por equipo.

## 3. Alcance
**Incluye (MVP):** tema e idioma por usuario.
**Fuera de alcance:** notificaciones, porque requieren otro servicio.
**Más adelante:** exportar ajustes.

## 4. Interfaces y API
| Método y ruta | Entrada | Salida | Errores | Permiso |
|---|---|---|---|---|
| GET /me/preferences | - | 200 `{"theme","lang"}` | 401 | usuario autenticado |
| PATCH /me/preferences | campos a cambiar | 200 objeto completo | 400, 401 | solo lo propio |

## 5. Requisitos
### Funcionales
| ID | Requisito | Prioridad | Objetivo |
|---|---|---|---|
| RF-001 | El sistema debe devolver los ajustes del usuario autenticado | Must | OBJ-1 |
| RF-002 | El sistema debe rechazar valores no permitidos sin cambiar lo guardado | Must | OBJ-1 |

### No funcionales
| ID | Requisito | Prioridad |
|---|---|---|
| RNF-001 | GET responde en menos de 200 ms (p95) con 50 peticiones/s | Should |

## 6. Escenarios
### ESC-001: ver ajustes en otro equipo (RF-001)
- Dado un usuario con tema oscuro guardado
- Cuando inicia sesión en otro navegador
- Entonces ve el tema oscuro

### ESC-002: valor inválido (RF-002)
- Dado un usuario autenticado
- Cuando envía el tema "morado"
- Entonces recibe 400 y su tema no cambia

## 7. Verificación
| Requisito | Método | Criterio de aceptación |
|---|---|---|
| RF-001 | prueba automática | ESC-001 pasa |
| RF-002 | prueba automática | ESC-002 pasa |
| RNF-001 | medición de carga | p95 < 200 ms |

## 8. Decisiones y alternativas descartadas
| Alternativa | Por qué sí o no |
|---|---|
| Sincronizar solo en el navegador | No: no cruza dispositivos |
| Guardar en el servidor | Sí: cumple OBJ-1 |

## 9. Supuestos y riesgos
| Supuesto o riesgo | Impacto si falla | Cómo comprobarlo |
|---|---|---|
| Los usuarios usan más de un equipo | La función no aporta | Revisar sesiones por usuario |

## 10. Preguntas abiertas
Ninguna
