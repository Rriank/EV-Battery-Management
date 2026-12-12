
USE ev_battery_management;


-- =========================================================
-- 1. BATTERY OVERVIEW VIEW
-- =========================================================
-- Combines battery, model and manufacturer information.

CREATE OR REPLACE VIEW battery_overview AS

SELECT
    b.battery_id,
    b.serial_number,

    bm.model_name,

    m.name AS manufacturer,

    bm.chemistry,

    b.initial_capacity_kwh,

    b.current_soc,

    b.current_soh,

    b.cycle_count,

    b.status

FROM batteries b

JOIN battery_models bm
    ON b.model_id = bm.model_id

JOIN manufacturers m
    ON bm.manufacturer_id = m.manufacturer_id;


-- =========================================================
-- 2. HEALTH RECORD TRIGGER
-- =========================================================
-- Whenever a new health record is inserted,
-- update the current battery values.

DELIMITER $$

CREATE TRIGGER after_health_insert

AFTER INSERT ON battery_health_records

FOR EACH ROW

BEGIN

    UPDATE batteries

    SET
        current_soh = NEW.soh,
        current_soc = NEW.soc,
        cycle_count = NEW.cycle_count

    WHERE battery_id = NEW.battery_id;

END$$

DELIMITER ;
