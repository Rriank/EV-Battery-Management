from flask import Blueprint, render_template, request, redirect, url_for, session
from app.db import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash
from app.graphs import (
    create_admin_status_graph,
    create_admin_soh_graph,
    create_user_soh_graph,
    create_user_soc_graph
)


main = Blueprint("main", __name__)


# =========================================================
# HOME
# =========================================================

@main.route("/")
def home():
    return render_template("role_selection.html")


# =========================================================
# ADMIN LOGIN
# =========================================================

@main.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM users
            WHERE email = %s
        """, (email,))

        user = cursor.fetchone()

        cursor.close()
        connection.close()

        if user and check_password_hash(
                user["password_hash"],
                password
        ):

            if user["role"] != "ADMIN":
                return "Access denied. Admin account required."

            session["user_id"] = user["user_id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            return redirect(url_for("main.admin"))

        return "Invalid admin email or password"

    return render_template("admin_login.html")


# =========================================================
# ADMIN REGISTRATION
# =========================================================

@main.route("/admin/register", methods=["GET", "POST"])
def admin_register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            return "Passwords do not match"

        password_hash = generate_password_hash(password)

        connection = get_db_connection()
        cursor = connection.cursor()

        try:

            cursor.execute("""
                INSERT INTO users
                (
                    name,
                    email,
                    phone,
                    password_hash,
                    role
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    'ADMIN'
                )
            """, (
                name,
                email,
                phone,
                password_hash
            ))

            connection.commit()

        except Exception as e:

            connection.rollback()

            cursor.close()
            connection.close()

            return f"Admin registration failed: {e}"

        cursor.close()
        connection.close()

        return redirect(url_for("main.admin_login"))

    return render_template("admin_register.html")


# =========================================================
# USER REGISTRATION
# =========================================================

@main.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            return "Passwords do not match"

        password_hash = generate_password_hash(password)

        connection = get_db_connection()
        cursor = connection.cursor()

        try:

            cursor.execute("""
                INSERT INTO users
                (
                    name,
                    email,
                    phone,
                    password_hash,
                    role
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    'OWNER'
                )
            """, (
                name,
                email,
                phone,
                password_hash
            ))

            connection.commit()

        except Exception as e:

            connection.rollback()

            cursor.close()
            connection.close()

            return f"Registration failed: {e}"

        cursor.close()
        connection.close()

        return redirect(url_for("main.login"))

    return render_template("register.html")


# =========================================================
# USER LOGIN
# =========================================================

@main.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM users
            WHERE email = %s
        """, (email,))

        user = cursor.fetchone()

        cursor.close()
        connection.close()

        if user and check_password_hash(
                user["password_hash"],
                password
        ):

            # Admin must use Admin Login
            if user["role"] == "ADMIN":
                return "Please use the Admin Login page."

            session["user_id"] = user["user_id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            return redirect(url_for("main.user"))

        return "Invalid email or password"

    return render_template("login.html")


# =========================================================
# LOGOUT
# =========================================================

@main.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("main.home"))


# =========================================================
# ADMIN DASHBOARD
# =========================================================

@main.route("/admin")
def admin():

    if "user_id" not in session:
        return redirect("/admin/login")

    if session["role"] != "ADMIN":
        return "Access denied"

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # -----------------------------------------
    # BASIC BATTERY STATISTICS
    # -----------------------------------------

    cursor.execute("""
        SELECT
            COUNT(*) AS total_batteries,
            SUM(status = 'ACTIVE') AS active_batteries,
            SUM(status = 'NEEDS_REPLACEMENT') AS replacement_batteries,
            AVG(current_soh) AS average_soh
        FROM batteries
    """)

    stats = cursor.fetchone()


    # -----------------------------------------
    # BATTERY STATUS GRAPH DATA
    # -----------------------------------------

    cursor.execute("""
        SELECT
            status,
            COUNT(*) AS count
        FROM batteries
        GROUP BY status
    """)

    status_data = cursor.fetchall()


    # -----------------------------------------
    # SOH GRAPH DATA
    # -----------------------------------------

    cursor.execute("""
        SELECT
            CASE
                WHEN current_soh >= 90 THEN '90-100%'
                WHEN current_soh >= 80 THEN '80-89%'
                WHEN current_soh >= 70 THEN '70-79%'
                ELSE 'Below 70%'
            END AS soh_range,
            COUNT(*) AS count
        FROM batteries
        GROUP BY soh_range
        ORDER BY soh_range DESC
    """)

    soh_data = cursor.fetchall()


    cursor.close()
    connection.close()


    # -----------------------------------------
    # CREATE MATPLOTLIB GRAPHS
    # -----------------------------------------

    create_admin_status_graph(status_data)

    create_admin_soh_graph(soh_data)


    return render_template(
        "admin_dashboard.html",
        stats=stats
    )

# =========================================================
# ADMIN - VIEW ALL BATTERIES
# =========================================================

@main.route("/batteries")
def batteries():

    # Only admin can access inventory
    if "user_id" not in session or session["role"] != "ADMIN":
        return redirect("/login")

    # Get selected status from URL
    selected_status = request.args.get("status", "ALL")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if selected_status == "ALL":

        cursor.execute("""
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
                ON bm.manufacturer_id = m.manufacturer_id
            ORDER BY b.battery_id
        """)

    else:

        cursor.execute("""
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
                ON bm.manufacturer_id = m.manufacturer_id
            WHERE b.status = %s
            ORDER BY b.battery_id
        """, (selected_status,))

    batteries = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "batteries.html",
        batteries=batteries,
        selected_status=selected_status
    )


# =========================================================
# ADMIN - ADD BATTERY
# =========================================================

@main.route("/batteries/add", methods=["GET", "POST"])
def add_battery():

    if "user_id" not in session:
        return redirect(url_for("main.admin_login"))

    if session["role"] != "ADMIN":
        return "Access denied"

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":

        model_id = request.form["model_id"]
        serial_number = request.form["serial_number"]
        manufacturing_date = request.form["manufacturing_date"]
        initial_capacity = request.form["initial_capacity"]
        current_soc = request.form["current_soc"]
        current_soh = request.form["current_soh"]
        cycle_count = request.form["cycle_count"]
        status = request.form["status"]

        try:

            cursor.execute("""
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
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
            """, (
                model_id,
                serial_number,
                manufacturing_date,
                initial_capacity,
                current_soc,
                current_soh,
                cycle_count,
                status
            ))

            connection.commit()

        except Exception as e:

            connection.rollback()

            cursor.close()
            connection.close()

            return f"Could not add battery: {e}"

        cursor.close()
        connection.close()

        return redirect(url_for("main.batteries"))

    # Get battery models
    cursor.execute("""
        SELECT
            bm.model_id,
            bm.model_name,
            m.name AS manufacturer

        FROM battery_models bm

        JOIN manufacturers m
            ON bm.manufacturer_id = m.manufacturer_id

        ORDER BY
            m.name,
            bm.model_name
    """)

    models = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "add_battery.html",
        models=models,
        is_user=False
    )


# =========================================================
# ADMIN - BATTERY DETAILS
# =========================================================

@main.route("/batteries/<int:battery_id>")
def battery_details(battery_id):

    if "user_id" not in session:
        return redirect(url_for("main.admin_login"))

    if session["role"] != "ADMIN":
        return "Access denied"

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # ---------------------------------------------
    # Battery information
    # ---------------------------------------------

    cursor.execute("""
        SELECT
            b.battery_id,
            b.serial_number,
            b.manufacturing_date,
            b.initial_capacity_kwh,
            b.current_soc,
            b.current_soh,
            b.cycle_count,
            b.status,

            bm.model_name,
            bm.chemistry,
            bm.nominal_capacity_kwh,
            bm.nominal_voltage,

            m.name AS manufacturer

        FROM batteries b

        JOIN battery_models bm
            ON b.model_id = bm.model_id

        JOIN manufacturers m
            ON bm.manufacturer_id = m.manufacturer_id

        WHERE b.battery_id = %s
    """, (battery_id,))

    battery = cursor.fetchone()

    if battery is None:

        cursor.close()
        connection.close()

        return "Battery not found", 404

    # ---------------------------------------------
    # Battery health history
    # ---------------------------------------------

    cursor.execute("""
        SELECT
            recorded_at,
            soc,
            soh,
            temperature,
            voltage,
            current,
            cycle_count,
            capacity_kwh

        FROM battery_health_records

        WHERE battery_id = %s

        ORDER BY recorded_at DESC
    """, (battery_id,))

    health_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "battery_details.html",
        battery=battery,
        health_records=health_records,
        is_user=False
    )


# =========================================================
# ADMIN - EDIT BATTERY
# =========================================================

@main.route(
    "/batteries/<int:battery_id>/edit",
    methods=["GET", "POST"]
)
def edit_battery(battery_id):

    if "user_id" not in session:
        return redirect(url_for("main.admin_login"))

    if session["role"] != "ADMIN":
        return "Access denied"

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":

        manufacturing_date = request.form["manufacturing_date"]
        initial_capacity = request.form["initial_capacity"]
        current_soc = request.form["current_soc"]
        current_soh = request.form["current_soh"]
        cycle_count = request.form["cycle_count"]
        status = request.form["status"]

        try:

            cursor.execute("""
                           UPDATE batteries
                           SET manufacturing_date   = %s,
                               initial_capacity_kwh = %s,
                               current_soc          = %s,
                               current_soh          = %s,
                               cycle_count          = %s,
                               status               = %s
                           WHERE battery_id = %s
                           """, (
                               manufacturing_date,
                               initial_capacity,
                               current_soc,
                               current_soh,
                               cycle_count,
                               status,
                               battery_id
                           ))

            connection.commit()

        except Exception as e:

            connection.rollback()

            cursor.close()
            connection.close()

            return f"Could not update battery: {e}"

        cursor.close()
        connection.close()

        return redirect(url_for("main.batteries"))

    cursor.execute("""
        SELECT *
        FROM batteries
        WHERE battery_id = %s
    """, (battery_id,))

    battery = cursor.fetchone()

    cursor.close()
    connection.close()

    if battery is None:
        return "Battery not found", 404

    return render_template(
        "edit_battery.html",
        battery=battery
    )


# =========================================================
# ADMIN - DELETE BATTERY
# =========================================================

@main.route("/batteries/<int:battery_id>/delete")
def delete_battery(battery_id):

    if "user_id" not in session:
        return redirect(url_for("main.admin_login"))

    if session["role"] != "ADMIN":
        return "Access denied"

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute("""
            DELETE FROM batteries
            WHERE battery_id = %s
        """, (battery_id,))

        connection.commit()

    except Exception as e:

        connection.rollback()

        cursor.close()
        connection.close()

        return f"Could not delete battery: {e}"

    cursor.close()
    connection.close()

    return redirect(url_for("main.batteries"))


# =========================================================
# ADMIN - ADD BATTERY HEALTH RECORD
# =========================================================

@main.route(
    "/batteries/<int:battery_id>/health/add",
    methods=["GET", "POST"]
)
def add_health_record(battery_id):

    if "user_id" not in session:
        return redirect(url_for("main.admin_login"))

    if session["role"] != "ADMIN":
        return "Access denied"

    connection = get_db_connection()
    cursor = connection.cursor()

    # Check battery exists
    cursor.execute("""
        SELECT battery_id
        FROM batteries
        WHERE battery_id = %s
    """, (battery_id,))

    battery = cursor.fetchone()

    if not battery:

        cursor.close()
        connection.close()

        return "Battery not found", 404

    if request.method == "POST":

        recorded_at = request.form["recorded_at"]
        soc = request.form["soc"]
        soh = request.form["soh"]
        temperature = request.form["temperature"]
        voltage = request.form["voltage"]
        current = request.form["current"]
        cycle_count = request.form["cycle_count"]
        capacity_kwh = request.form["capacity_kwh"]

        try:

            cursor.execute("""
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
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
            """, (
                battery_id,
                recorded_at,
                soc,
                soh,
                temperature,
                voltage,
                current,
                cycle_count,
                capacity_kwh
            ))

            connection.commit()

        except Exception as e:

            connection.rollback()

            cursor.close()
            connection.close()

            return f"Could not add health record: {e}"

        cursor.close()
        connection.close()

        return redirect(
            url_for(
                "main.battery_details",
                battery_id=battery_id
            )
        )

    cursor.close()
    connection.close()

    return render_template(
        "add_health.html",
        battery_id=battery_id
    )


# =========================================================
# USER DASHBOARD
# =========================================================

@main.route("/user")
def user():

    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)


    # -----------------------------------------
    # BASIC USER STATISTICS
    # -----------------------------------------

    cursor.execute("""
        SELECT
            COUNT(*) AS total_batteries,
            AVG(b.current_soh) AS average_soh
        FROM batteries b
        JOIN ownership_history oh
            ON b.battery_id = oh.battery_id
        WHERE oh.owner_id = %s
        AND oh.end_date IS NULL
    """, (user_id,))

    stats = cursor.fetchone()


    # -----------------------------------------
    # USER BATTERY DATA
    # -----------------------------------------

    cursor.execute("""
        SELECT
            b.serial_number,
            b.current_soh,
            b.current_soc
        FROM batteries b
        JOIN ownership_history oh
            ON b.battery_id = oh.battery_id
        WHERE oh.owner_id = %s
        AND oh.end_date IS NULL
        ORDER BY b.battery_id
    """, (user_id,))

    battery_data = cursor.fetchall()


    cursor.close()
    connection.close()


    # -----------------------------------------
    # CREATE GRAPHS
    # -----------------------------------------

    create_user_soh_graph(battery_data)

    create_user_soc_graph(battery_data)


    return render_template(
        "user_dashboard.html",
        stats=stats
    )

# =========================================================
# USER - VIEW MY BATTERIES
# =========================================================

@main.route("/user/batteries")
def user_batteries():

    if "user_id" not in session:
        return redirect(url_for("main.login"))

    user_id = session["user_id"]

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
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
            ON bm.manufacturer_id = m.manufacturer_id

        JOIN ownership_history oh
            ON b.battery_id = oh.battery_id

        WHERE oh.owner_id = %s
        AND oh.end_date IS NULL

        ORDER BY b.battery_id
    """, (user_id,))

    batteries = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "batteries.html",
        batteries=batteries,
        is_user=True
    )


# =========================================================
# USER - BATTERY DETAILS
# =========================================================

@main.route("/user/batteries/<int:battery_id>")
def user_battery_details(battery_id):

    if "user_id" not in session:
        return redirect(url_for("main.login"))

    user_id = session["user_id"]

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # ---------------------------------------------
    # Make sure battery belongs to logged-in user
    # ---------------------------------------------

    cursor.execute("""
        SELECT
            b.battery_id,
            b.serial_number,
            b.manufacturing_date,
            b.initial_capacity_kwh,
            b.current_soc,
            b.current_soh,
            b.cycle_count,
            b.status,

            bm.model_name,
            bm.chemistry,
            bm.nominal_capacity_kwh,
            bm.nominal_voltage,

            m.name AS manufacturer

        FROM batteries b

        JOIN battery_models bm
            ON b.model_id = bm.model_id

        JOIN manufacturers m
            ON bm.manufacturer_id = m.manufacturer_id

        JOIN ownership_history oh
            ON b.battery_id = oh.battery_id

        WHERE b.battery_id = %s
        AND oh.owner_id = %s
        AND oh.end_date IS NULL
    """, (
        battery_id,
        user_id
    ))

    battery = cursor.fetchone()

    if battery is None:

        cursor.close()
        connection.close()

        return "Battery not found or you do not own this battery.", 403

    # ---------------------------------------------
    # Health history
    # ---------------------------------------------

    cursor.execute("""
        SELECT
            recorded_at,
            soc,
            soh,
            temperature,
            voltage,
            current,
            cycle_count,
            capacity_kwh

        FROM battery_health_records

        WHERE battery_id = %s

        ORDER BY recorded_at DESC
    """, (battery_id,))

    health_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "battery_details.html",
        battery=battery,
        health_records=health_records,
        is_user=True
    )


# =========================================================
# USER - REGISTER BATTERY
# =========================================================

@main.route(
    "/user/batteries/register",
    methods=["GET", "POST"]
)
def register_battery():

    if "user_id" not in session:
        return redirect(url_for("main.login"))

    user_id = session["user_id"]

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # =====================================================
    # CONFIRM EXISTING BATTERY REGISTRATION
    # =====================================================

    if (
        request.method == "POST"
        and request.form.get("action") == "confirm"
    ):

        battery_id = request.form["battery_id"]

        # Check battery exists
        cursor.execute("""
            SELECT battery_id
            FROM batteries
            WHERE battery_id = %s
        """, (battery_id,))

        battery = cursor.fetchone()

        if not battery:

            cursor.close()
            connection.close()

            return "Battery not found", 404

        # Check current owner
        cursor.execute("""
            SELECT owner_id
            FROM ownership_history

            WHERE battery_id = %s
            AND end_date IS NULL
        """, (battery_id,))

        existing_owner = cursor.fetchone()

        if existing_owner:

            cursor.close()
            connection.close()

            if existing_owner["owner_id"] == user_id:
                return "This battery is already registered to you."

            return "This battery is already registered to another user."

        # Create ownership
        try:

            cursor.execute("""
                INSERT INTO ownership_history
                (
                    battery_id,
                    owner_id,
                    start_date,
                    end_date,
                    transfer_reason
                )

                VALUES
                (
                    %s,
                    %s,
                    CURDATE(),
                    NULL,
                    'User registered battery'
                )
            """, (
                battery_id,
                user_id
            ))

            connection.commit()

        except Exception as e:

            connection.rollback()

            cursor.close()
            connection.close()

            return f"Could not register battery: {e}"

        cursor.close()
        connection.close()

        return redirect(url_for("main.user_batteries"))


    # =====================================================
    # SEARCH BATTERY USING SERIAL NUMBER
    # =====================================================

    if request.method == "POST":

        serial_number = request.form["serial_number"].strip()

        cursor.execute("""
            SELECT
                b.battery_id,
                b.serial_number,
                b.manufacturing_date,
                b.initial_capacity_kwh,
                b.current_soc,
                b.current_soh,
                b.cycle_count,
                b.status,

                bm.model_name,
                bm.chemistry,
                bm.nominal_capacity_kwh,
                bm.nominal_voltage,

                m.name AS manufacturer

            FROM batteries b

            JOIN battery_models bm
                ON b.model_id = bm.model_id

            JOIN manufacturers m
                ON bm.manufacturer_id = m.manufacturer_id

            WHERE b.serial_number = %s
        """, (serial_number,))

        battery = cursor.fetchone()

        # -------------------------------------------------
        # BATTERY FOUND
        # -------------------------------------------------

        if battery:

            # Check current owner
            cursor.execute("""
                SELECT owner_id
                FROM ownership_history

                WHERE battery_id = %s
                AND end_date IS NULL
            """, (battery["battery_id"],))

            existing_owner = cursor.fetchone()

            if existing_owner:

                cursor.close()
                connection.close()

                if existing_owner["owner_id"] == user_id:
                    return "This battery is already registered to you."

                return "This battery is already registered to another user."

            cursor.close()
            connection.close()

            return render_template(
                "register_battery.html",
                battery=battery
            )


        # -------------------------------------------------
        # BATTERY NOT FOUND
        # CREATE REQUEST
        # -------------------------------------------------

        cursor.execute("""
            SELECT request_id

            FROM battery_registration_requests

            WHERE user_id = %s
            AND serial_number = %s
            AND status = 'PENDING'
        """, (
            user_id,
            serial_number
        ))

        existing_request = cursor.fetchone()

        if existing_request:

            cursor.close()
            connection.close()

            return render_template(
                "register_battery.html",
                message="You already have a pending request for this battery."
            )

        # Create registration request
        try:

            cursor.execute("""
                INSERT INTO battery_registration_requests
                (
                    user_id,
                    serial_number,
                    status
                )

                VALUES
                (
                    %s,
                    %s,
                    'PENDING'
                )
            """, (
                user_id,
                serial_number
            ))

            connection.commit()

        except Exception as e:

            connection.rollback()

            cursor.close()
            connection.close()

            return f"Could not create registration request: {e}"

        cursor.close()
        connection.close()

        return render_template(
            "register_battery.html",
            message=(
                "Battery was not found in inventory. "
                "A registration request has been sent to the Admin."
            )
        )

    cursor.close()
    connection.close()

    return render_template("register_battery.html")


# =========================================================
# ADMIN - VIEW BATTERY REGISTRATION REQUESTS
# =========================================================

@main.route("/admin/battery-requests")
def battery_requests():

    if "user_id" not in session:
        return redirect(url_for("main.admin_login"))

    if session["role"] != "ADMIN":
        return "Access denied"

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            r.request_id,
            r.serial_number,
            r.request_date,
            r.status,
            u.name AS user_name,
            u.email

        FROM battery_registration_requests r

        JOIN users u
            ON r.user_id = u.user_id

        ORDER BY r.request_date DESC
    """)

    requests = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "battery_requests.html",
        requests=requests
    )


# =========================================================
# ADMIN - APPROVE BATTERY REQUEST
# =========================================================

@main.route(
    "/admin/battery-requests/<int:request_id>/approve",
    methods=["GET", "POST"]
)
def approve_battery_request(request_id):

    if "user_id" not in session:
        return redirect(url_for("main.admin_login"))

    if session["role"] != "ADMIN":
        return "Access denied"

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    # Get request
    cursor.execute("""
        SELECT
            r.request_id,
            r.user_id,
            r.serial_number,
            r.status,
            u.name AS user_name,
            u.email

        FROM battery_registration_requests r

        JOIN users u
            ON r.user_id = u.user_id

        WHERE r.request_id = %s
    """, (request_id,))

    registration_request = cursor.fetchone()

    if registration_request is None:

        cursor.close()
        connection.close()

        return "Registration request not found", 404

    if registration_request["status"] != "PENDING":

        cursor.close()
        connection.close()

        return "This request has already been processed."

    # =====================================================
    # ADMIN SUBMITS BATTERY INFORMATION
    # =====================================================

    if request.method == "POST":

        model_id = request.form["model_id"]
        manufacturing_date = request.form["manufacturing_date"]
        initial_capacity = request.form["initial_capacity"]
        current_soc = request.form["current_soc"]
        current_soh = request.form["current_soh"]
        cycle_count = request.form["cycle_count"]
        status = request.form["status"]

        serial_number = registration_request["serial_number"]
        user_id = registration_request["user_id"]

        try:

            # ---------------------------------------------
            # Check whether battery was already added
            # ---------------------------------------------

            cursor.execute("""
                SELECT battery_id
                FROM batteries
                WHERE serial_number = %s
            """, (serial_number,))

            existing_battery = cursor.fetchone()

            if existing_battery:

                battery_id = existing_battery["battery_id"]

            else:

                # -----------------------------------------
                # Add battery to official inventory
                # -----------------------------------------

                cursor.execute("""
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
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s
                    )
                """, (
                    model_id,
                    serial_number,
                    manufacturing_date,
                    initial_capacity,
                    current_soc,
                    current_soh,
                    cycle_count,
                    status
                ))

                battery_id = cursor.lastrowid

            # ---------------------------------------------
            # Check existing owner
            # ---------------------------------------------

            cursor.execute("""
                SELECT owner_id
                FROM ownership_history

                WHERE battery_id = %s
                AND end_date IS NULL
            """, (battery_id,))

            existing_owner = cursor.fetchone()

            if existing_owner:

                connection.rollback()

                cursor.close()
                connection.close()

                return "This battery is already registered to another user."

            # ---------------------------------------------
            # Create ownership
            # ---------------------------------------------

            cursor.execute("""
                INSERT INTO ownership_history
                (
                    battery_id,
                    owner_id,
                    start_date,
                    end_date,
                    transfer_reason
                )

                VALUES
                (
                    %s,
                    %s,
                    CURDATE(),
                    NULL,
                    'Admin approved user battery registration'
                )
            """, (
                battery_id,
                user_id
            ))

            # ---------------------------------------------
            # Mark request as approved
            # ---------------------------------------------

            cursor.execute("""
                UPDATE battery_registration_requests

                SET status = 'APPROVED'

                WHERE request_id = %s
            """, (request_id,))

            # ---------------------------------------------
            # Commit everything together
            # ---------------------------------------------

            connection.commit()

        except Exception as e:

            connection.rollback()

            cursor.close()
            connection.close()

            return f"Could not approve request: {e}"

        cursor.close()
        connection.close()

        return redirect(
            url_for("main.battery_requests")
        )


    # =====================================================
    # GET - SHOW APPROVAL FORM
    # =====================================================

    cursor.execute("""
        SELECT
            bm.model_id,
            bm.model_name,
            m.name AS manufacturer

        FROM battery_models bm

        JOIN manufacturers m
            ON bm.manufacturer_id = m.manufacturer_id

        ORDER BY
            m.name,
            bm.model_name
    """)

    models = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "approve_battery_request.html",
        registration_request=registration_request,
        models=models
    )


# =========================================================
# ADMIN - REJECT BATTERY REQUEST
# =========================================================

@main.route(
    "/admin/battery-requests/<int:request_id>/reject"
)
def reject_battery_request(request_id):

    if "user_id" not in session:
        return redirect(url_for("main.admin_login"))

    if session["role"] != "ADMIN":
        return "Access denied"

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE battery_registration_requests

        SET status = 'REJECTED'

        WHERE request_id = %s
        AND status = 'PENDING'
    """, (request_id,))

    connection.commit()

    cursor.close()
    connection.close()

    return redirect(
        url_for("main.battery_requests")
    )