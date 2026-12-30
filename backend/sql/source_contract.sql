-- What each source system must deliver before its records may be matched.
-- One row per check. "block" stops the pipeline, "warn" is reported to the data owner.
WITH
all_sources AS (
    SELECT external_id, source_system, first_name, last_name, country, date_of_birth FROM kyc
    UNION ALL
    SELECT external_id, source_system, first_name, last_name, country, date_of_birth FROM cbs
    UNION ALL
    SELECT external_id, source_system, first_name, last_name, country, NULL FROM crm
    UNION ALL
    SELECT external_id, source_system, first_name, last_name, NULL, date_of_birth FROM risk
),
-- Core banking sends dd/mm/yyyy, the others yyyy-mm-dd. date() gives NULL for an impossible date.
births AS (
    SELECT source_system, date_of_birth AS sent,
           date(CASE WHEN source_system = 'CBS'
                     THEN substr(date_of_birth, 7, 4) || '-' || substr(date_of_birth, 4, 2) || '-' || substr(date_of_birth, 1, 2)
                     ELSE date_of_birth END) AS born
    FROM all_sources
    WHERE source_system <> 'CRM'
),
results AS (
    SELECT 'record id is present and unique' AS check_name, 'block' AS severity, source_system,
           COUNT(*) - COUNT(DISTINCT NULLIF(external_id, '')) AS failed, COUNT(*) AS checked
    FROM all_sources GROUP BY source_system

    UNION ALL
    SELECT 'first and last name are present', 'block', source_system,
           SUM(COALESCE(first_name, '') = '' OR COALESCE(last_name, '') = ''), COUNT(*)
    FROM all_sources GROUP BY source_system

    UNION ALL
    SELECT 'birth date is a real date', 'block', source_system, SUM(born IS NULL), COUNT(*)
    FROM births GROUP BY source_system

    UNION ALL
    SELECT 'country code has the agreed length', 'block', source_system,
           SUM(length(COALESCE(country, '')) <> CASE source_system WHEN 'KYC' THEN 3 ELSE 2 END), COUNT(*)
    FROM all_sources WHERE source_system <> 'RISK' GROUP BY source_system

    UNION ALL
    SELECT 'a sanctioned customer names the sanctions list', 'block', 'KYC',
           SUM(is_sanctioned = 'True' AND COALESCE(sanctions_list, '') = ''), COUNT(*)
    FROM kyc

    UNION ALL
    SELECT 'a verified customer has an identity check that is still valid', 'warn', 'KYC',
           SUM(kyc_status = 'VERIFIED' AND COALESCE(kyc_expiry_at, '') < strftime('%Y-%m-%dT%H:%M:%S', 'now')), COUNT(*)
    FROM kyc

    UNION ALL
    SELECT 'customer is 18 or older', 'warn', source_system, SUM(born > date('now', '-18 years')), COUNT(*)
    FROM births GROUP BY source_system
)
SELECT check_name, severity, source_system, failed, checked
FROM results
ORDER BY failed > 0 DESC, severity, check_name, source_system;
