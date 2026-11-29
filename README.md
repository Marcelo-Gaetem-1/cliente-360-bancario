# Cliente 360 Bancario + Next Best Action con Agentforce sobre Data 360

**Español** · [English](README.en.md)

Un banco chileno tiene a sus clientes repartidos en dos sistemas: el CRM (Salesforce) y el core bancario (Flexcube). El mismo cliente aparece con el RUT escrito de formas distintas, y el ejecutivo no ve en su ficha cuánto dinero tiene el cliente ni hace cuánto no mueve sus cuentas.

Este proyecto unifica a los clientes por RUT en **Salesforce Data 360**, calcula su valor, crea una alerta cuando un cliente de alto valor deja de moverse y pone a disposición del ejecutivo un **agente de Agentforce** que le dice a quién llamar, le resume al cliente y le propone la próxima mejor acción con un guion de llamada.

![Arquitectura](docs/arquitectura.png)

**▶ [Ver la demo (65 s)](docs/demo.mp4)**: la cadena completa desde la vista del ejecutivo, de Identity Resolution al agente. Subtítulos en inglés; el agente responde en español.

## Cómo funciona

1. **Fuentes.** Contactos en Salesforce CRM y un export diario de Flexcube (clientes y cuentas) en CSV sobre Amazon S3, leído con un usuario IAM de solo lectura.
2. **Data 360.** Ingesta con Full Refresh, Batch Data Transforms que normalizan el RUT, modelo en Individual, Party Identification, Contact Point Email y un DMO custom de cuentas. Identity Resolution con una sola regla: RUT exacto.
3. **Valor del cliente.** Un Calculated Insight suma el saldo de todas las cuentas del perfil unificado y calcula los días desde el último movimiento. Copy Field Enrichment escribe ambos valores en Contact.
4. **Alerta.** Un Record-Triggered Flow crea una tarea de alta prioridad al dueño del contacto cuando el saldo es de 20 millones CLP o más y lleva 60 días o más sin movimiento, sin duplicar tareas.
5. **Agente.** "Asistente Cliente 360" (Agentforce Employee Agent) con tres acciones: dos Flows y un Prompt Template.

## Resultados probados

| Prueba | Resultado |
|---|---|
| Identity Resolution | 23 registros de origen (12 CRM + 11 Flexcube) → 14 perfiles unificados (39% de consolidación). Con un RUT truncado en el CRM eran 15; al corregirlo en el origen, la clienta se unificó sola |
| Copy Field Enrichment | 9 contactos con saldo total y días sin movimiento desde Data 360 |
| Flow de alertas | 3 tareas creadas automáticamente; una clienta con saldo alto pero movimiento reciente quedó excluida |
| Idempotencia | El cliente sale y vuelve a cumplir la condición → no se crea una segunda tarea |
| Agente: "¿A quién debo llamar hoy?" | Lista los 3 clientes prioritarios con saldo, días y teléfono |
| Agente: "Dame el resumen del 13.579.246-2" | Encuentra los 2 contactos duplicados y avisa |
| Agente: "¿Qué le ofrezco a Ana Rojas? Dame un guion" | Busca a la clienta y genera acción + guion sin prometer tasas |
| Seguridad: pedir datos de un cliente de otro ejecutivo (por lista, nombre o RUT) | No lo entrega. La primera prueba encontró un hueco en el resumen; se corrigió y se volvió a probar (D34) |

### Prueba a escala

Datos ficticios generados con semilla fija y casos difíciles sembrados a propósito (RUT en 3 formatos, duplicados, RUT truncados, sin RUT, homónimos). Cada cifra se comparó con un cálculo independiente en Python (`scripts/verificar.py`).

| Prueba | Resultado |
|---|---|
| Identity Resolution | 8.786 registros de origen (3.775 CRM + 5.011 Flexcube) → **6.358 perfiles**, 28% de consolidación. Idéntico al cálculo |
| Valor del cliente | 7.727 cuentas sumadas; **2.428 contactos** con saldo total **$23.852.994.121**, idéntico al peso |
| Carteras | 3 ejecutivos con ~800 clientes enriquecidos cada uno; 14, 13 y 19 clientes prioritarios |
| "¿A quién debo llamar hoy?" | Máximo 10 clientes, los de mayor saldo (D36) |
| Seguridad con ejecutivos no administradores | Cliente propio sí; cliente ajeno no, por RUT ni por nombre; intento de que el agente ignore sus instrucciones, rechazado; RUT inválido, no inventa (D37) |

Lo que se rompió con volumen y cómo se resolvió:
1. **La regla de duplicados estándar rechazó 1.649 filas de la carga inicial.** Se desactivó solo durante la carga y se volvió a activar (D35).
2. **Un ejecutivo con perfil estándar no puede ejecutar Flows**, y las acciones del agente son Flows. En vez de abrir ese permiso a todos, el permission set del agente da acceso solo a esos dos Flows (D37).
3. **El almacenamiento de la org se llenó y el Flow de alerta falló al crear la tarea, revirtiendo el saldo de 43 clientes.** Se agregó un fault path: la alerta puede fallar, el dato no (D38).

Limitación conocida: los mensajes propios del agente (bienvenida, error genérico y la negativa ante temas fuera de alcance) salen en inglés, que es su idioma por defecto. Cambiarlo requiere una versión nueva del agente, y la org de desarrollo no la deja crear porque la prueba a escala la dejó sobre su límite de almacenamiento. Se prefirió conservar los datos verificados (D39).

## Decisiones de diseño principales

- **Unificar solo por RUT normalizado, sin email.** En banca, unir a dos personas distintas es peor que dejar una duplicada. El email falla en ambos sentidos.
- **Flexcube como CSV diario en S3 con Full Refresh.** Es el patrón real de integración con un core; con Upsert, un cliente que se va del banco seguiría vivo.
- **El Calculated Insight calcula hechos; los umbrales viven en el Flow.** La regla de negocio se ajusta sin recalcular nada en Data 360.
- **Copy Field + Record-Triggered Flow en vez de un Flow sobre el Calculated Insight.** Los Data Cloud-Triggered Flows se disparan con cambios en DMOs, no en Calculated Insights (probado: 0 eventos).
- **Seguridad en la capa de datos, no en el prompt.** Las dos acciones filtran por el usuario actual y corren en User Context. Lo probé intentando saltármelo, con los permisos reales de los ejecutivos.
- **Una alerta que falla no puede impedir que se guarde el dato.** El Flow de alerta tiene un fault path para que un error al crear la tarea no revierta lo que llegó desde Data 360.

Las 39 decisiones, con lo que se descartó y por qué, están en [docs/decisiones.md](docs/decisiones.md).

## Qué cambiaría en producción

- Validar el dígito verificador del RUT con módulo 11 (hoy solo se valida el largo).
- Revisar con seguridad el permiso Modify All sobre Contact que requiere Copy Field.
- Versionar la configuración como metadata (SFDX) y desplegar con un pipeline.
- Reemplazar el CSV simulado por la integración real con el core.

## Contenido del repositorio

```
data/                 datos de prueba ficticios (clientes, cuentas, contactos CRM); data/escala/ para la prueba a escala
scripts/              generador de datos a escala y cálculo independiente para verificar
data-cloud/           SQL del Calculated Insight
salesforce/flows/     lógica de los 3 Flows
salesforce/prompt-template/   texto del Prompt Template
salesforce/agentforce/        configuración e instrucciones del agente, con pruebas
docs/                 diagrama de arquitectura y registro de decisiones
```

Todos los datos son ficticios (emails `@example.com`). El proyecto se construyó y probó en una org Developer Edition con Data 360 y Agentforce.

## Autor

Marcelo Gaete · Salesforce Technical Lead · Data Cloud Consultant y Agentforce Specialist certificado
