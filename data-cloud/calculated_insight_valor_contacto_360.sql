-- Calculated Insight: Valor_Contacto_360 (Data 360 SQL, refresco cada 24 h)
-- Calcula por contacto del CRM el saldo total y los días desde el último movimiento,
-- sumando todas las cuentas Flexcube del perfil unificado (Identity Resolution por RUT).
-- Dimensión única = Id de Contact, requisito de Copy Field Enrichment (match por Primary Key).

SELECT
    l2.SourceRecordId__c AS contacto_id__c,
    SUM(Cuenta_Bancaria__dlm.saldo_clp__c) AS saldo_total__c,
    MIN(DATEDIFF('day', Cuenta_Bancaria__dlm.fecha_ultimo_movimiento__c, CURRENT_DATE())) AS dias_sin_movimiento__c
FROM Cuenta_Bancaria__dlm
-- cuenta → registro Flexcube del cliente → perfil unificado
JOIN UnifiedLinkssotIndividualC360__dlm l1
    ON Cuenta_Bancaria__dlm.id_cliente__c = l1.SourceRecordId__c
-- perfil unificado → registros de origen del CRM (Contact)
JOIN UnifiedLinkssotIndividualC360__dlm l2
    ON l1.UnifiedRecordId__c = l2.UnifiedRecordId__c
WHERE l2.ssot__DataSourceObjectId__c = 'Normalizacion_RUT_Contact'
GROUP BY l2.SourceRecordId__c
