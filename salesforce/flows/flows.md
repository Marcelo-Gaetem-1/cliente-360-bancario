# Flows

## 1. Contacto_Alerta_Alto_Valor_Inactivo (Record-Triggered, versión 4 activa)

- **Objeto:** Contact · after save · crear o actualizar
- **Condición de entrada:** `Saldo_Total_360__c >= 20000000` AND `Dias_Sin_Movimiento_360__c >= 60`
- **Cuándo:** solo cuando el registro se actualiza para cumplir la condición
- **Get Records `Buscar_Tarea_Abierta`:** Task con `WhoId = $Record.Id`, `Subject = "Cliente alto valor sin movimiento"`, `IsClosed = false`
- **Decisión `Tiene_Tarea`:** si no hay tarea abierta → crear Task
- **Create Task:** `WhoId = $Record.Id`, `OwnerId = $Record.OwnerId`, prioridad High, estado Not Started, descripción con saldo y días

Doble idempotencia: el disparo "solo al pasar a cumplir" más la búsqueda de tarea abierta.

**Fault path en Create Task (v4, D38):** si la tarea no se puede crear, una Assignment guarda `$Flow.FaultMessage` y el Flow termina sin error. Así un fallo de la alerta no revierte la escritura de Copy Field que lo disparó.

## 2. Agente_Clientes_a_Llamar_Hoy (Autolaunched, acción de Agentforce)

- **Input:** `consulta` (texto, opcional; Agentforce exige al menos un input y este no filtra)
- **Get Records:** Contact con `OwnerId = $User.Id`, `Saldo_Total_360__c >= 20000000`, `Dias_Sin_Movimiento_360__c >= 60`, orden por saldo descendente, **máximo 10 registros** (v4, D36)
- **Output:** `clientesPrioritarios` (Id, Name, RUT__c, saldo, días, Phone)

El filtro por usuario actual vive en el Flow: el ejecutivo solo ve su cartera, sin depender del modelo de lenguaje.

Los dos Flows del agente corren en **User Context** (respetan permisos de objeto, campo y registro). Ver D34.

Los ejecutivos no tienen el permiso global "Run Flows": acceden a estos dos Flows por el permission set "Acceso Asistente Cliente 360" (Flow Access), y ambos Flows tienen marcado "Override default behavior and restrict access to enabled profiles or permission sets". Ver D37.

## 3. Agente_Resumen_de_Cliente (Autolaunched, acción de Agentforce)

- **Input:** `clienteBuscado` (nombre completo o RUT, con o sin formato)
- **Fórmula `rutNormalizado`:** `UPPER(SUBSTITUTE(SUBSTITUTE(TRIM({!clienteBuscado}), ".", ""), "-", ""))`
- **Get Records:** Contact donde (`RUT_Normalizado__c = rutNormalizado` OR `Name = clienteBuscado`) AND `OwnerId = $User.Id` (v2, D34)
- **Output:** `contactosEncontrados` (Id, Name, RUT__c, saldo, días, Phone, Email). Puede traer más de uno si hay duplicados.
