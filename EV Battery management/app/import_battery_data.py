import pandas as pd
from app.db import get_db_connection


# CSV files
BATTERY_FILE = "batteries_filtered.csv"
HEALTH_FILE = "battery_health_records_filtered.csv"


connection = get_db_connection()
cursor = connection.cursor()


try:
    # -------------------------------------------------
    # 1. Create a manufacturer
    # -------------------------------------------------

    cursor.execute("""
        INSERT INTO manufacturers (name)
        VALUES ('Dataset Manufacturer')
    """)

    manufacturer_id = cursor.lastrowid


    # -------------------------------------------------
    # 2. Create a battery model
    # -------------------------------------------------

    cursor.execute("""
        INSERT INTO battery_models
        (
            manufacturer_id,
            model_name,
            chemistry,
            nominal_capacity_kwh,
            nominal_voltage
        )
        VALUES
        (%s, %s, %s, %s, %s)
    """, (
        manufacturer_id,
                "Dataset Battery Model",
        "LFP",
        2.5,
        3.7
    ))

    model_id = cursor.lastrowid


    # -------------------------------------------------
    # 3. Read battery CSV
    # -------------------------------------------------

    batteries = pd.read_csv(BATTERY_FILE)


    # -------------------------------------------------
    # 4. Insert batteries
    # -------------------------------------------------

    battery_query = """
        INSERT INTO batteries
        (
            model_id,
            serial_number,
            manufacturing_date,
            initial_capacity_kwh,
            current_soc,
            current_soh,
            cycle_count,
            status
        )
        VALUES
        (
            %s, %s, %s, %s, %s, %s, %s, %s
        )
    """


    for _, row in batteries.iterrows():

        cursor.execute(
            battery_query,
            (
                model_id,
                row["serial_number"],
                "2025-01-01",
                row["initial_capacity_kwh"],
                100,
                row["current_soh"],
                row["cycle_count"],
                "ACTIVE"
            )
        )


    # -------------------------------------------------
    # 5. Read health CSV
    # -------------------------------------------------

    health = pd.read_csv(HEALTH_FILE)


    # -------------------------------------------------
    # 6. Insert health records
    # -------------------------------------------------

    health_query = """
        INSERT INTO battery_health_records
        (
            battery_id,
            recorded_at,
            soc,
            soh,
            temperature,
            voltage,
            current,
            cycle_count,
            capacity_kwh
        )
        VALUES
        (
            %s, NOW(), %s, %s, %s, %s, %s, %s, %s
        )
    """


    for _, row in health.iterrows():

        # Find battery_id using serial number
        cursor.execute(
            """
            SELECT battery_id
            FROM batteries
            WHERE serial_number = %s
            """,
            (row["serial_number"],)
        )

        result = cursor.fetchone()

        if result:

            battery_id = result[0]

            cursor.execute(
                health_query,
                (
                    battery_id,
                    100,
                    row["soh"],
                    row["temperature"],
                    row["voltage"],
                    row["current"],
                    row["cycle_count"],
                    row["capacity_kwh"]
                )
            )


    # -------------------------------------------------
    # 7. Save everything
    # -------------------------------------------------

    connection.commit()

    print("===================================")
    print("Battery data imported successfully!")
    print("Batteries imported:", len(batteries))
    print("Health records imported:", len(health))
    print("===================================")


except Exception as e:

    connection.rollback()

    print("Import failed.")
    print("Error:", e)


finally:

    cursor.close()
    connection.close()