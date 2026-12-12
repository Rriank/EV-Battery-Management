# \# EV Battery Management System

# 

# A web application for tracking electric vehicle (EV) batteries across their lifecycle — from manufacturing and ownership to ongoing health monitoring. Built with \*\*Flask\*\* and \*\*MySQL\*\* as a database-focused class project.

# 

# \## Features

# 

# \### Admin

# \- Dashboard with fleet statistics (total batteries, active, needing replacement, average health)

# \- Full battery inventory: add, view, edit and delete batteries

# \- Record health readings (SOC, SOH, temperature, voltage, current, cycle count)

# \- Review user battery registration requests — approve or reject

# 

# \### Owner (User)

# \- Personal dashboard showing only the batteries they own

# \- Claim a battery by serial number

# \- Request registration of a battery that isn't in the system yet

# \- View health history of their own batteries

# 

# \### Database-level automation

# \- A trigger syncs a battery's current SOC / SOH / cycle count whenever a new health record is inserted

# \- A trigger flags a battery as `NEEDS\_REPLACEMENT` when its SOH drops below 70%

# \- Views provide ready-made summaries for batteries, faults and maintenance costs

# 

# \## Tech Stack

# 

# | Layer | Technology |

# |---|---|

# | Backend | Python, Flask (Blueprints, app factory pattern) |

# | Database | MySQL (raw SQL via `mysql-connector-python`) |

# | Frontend | Jinja2 templates, HTML/CSS |

# | Security | Password hashing (Werkzeug), parameterized queries, session-based role checks |

# 

# \## Project Structure

# 

# ```

# EV Battery management/

# ├── run.py                  # App entry point

# ├── requirements.txt

# ├── app/

# │   ├── \_\_init\_\_.py         # App factory, blueprint registration

# │   ├── db.py               # MySQL connection helper

# │   ├── routes.py           # All routes (auth, admin, user, registration flow)

# │   └── templates/          # Jinja2 HTML templates

# └── database/

# &#x20;   ├── schema.sql          # Tables, constraints, indexes

# &#x20;   └── advanced.sql        # Views and triggers

# ```

# 

# \## Database Design

# 

# The schema has 13 core tables:

# 

# `users`, `manufacturers`, `battery\_models`, `batteries`, `vehicles`, `battery\_installations`, `charging\_sessions`, `battery\_health\_records`, `battery\_faults`, `maintenance\_records`, `ownership\_history`, `second\_life\_records`, `recycling\_records`

# 

# plus `battery\_registration\_requests` for the user-to-admin registration workflow.

# 

# Key design decisions:

# \- \*\*Ownership is temporal.\*\* Ownership lives in `ownership\_history`, not a column on `batteries`. The current owner is the row where `end\_date IS NULL`, which also preserves a full history of past owners.

# \- \*\*Constraints enforce data integrity.\*\* `CHECK` constraints keep SOC/SOH between 0–100, capacities positive, and dates consistent; foreign keys use `RESTRICT` or `CASCADE` as appropriate.

# \- \*\*Business rules live in the database\*\* via triggers, so they apply no matter how data is inserted.

# 

# \## Setup

# 

# \### Prerequisites

# \- Python 3.10+

# \- MySQL Server 8.0+

# 

# \### 1. Clone and install dependencies

# ```bash

# git clone <your-repo-url>

# cd "EV Battery management"

# python -m venv .venv

# source .venv/bin/activate        # Windows: .venv\\Scripts\\activate

# pip install -r requirements.txt

# ```

# 

# \### 2. Create the database

# Run the SQL files in MySQL (Workbench or CLI), in this order:

# ```bash

# mysql -u root -p < database/schema.sql

# mysql -u root -p < database/advanced.sql

# ```

# 

# Then create the registration requests table:

# ```sql

# USE ev\_battery\_management;

# 

# CREATE TABLE battery\_registration\_requests (

# &#x20;   request\_id INT AUTO\_INCREMENT PRIMARY KEY,

# &#x20;   user\_id INT NOT NULL,

# &#x20;   serial\_number VARCHAR(100) NOT NULL,

# &#x20;   status ENUM('PENDING','APPROVED','REJECTED') DEFAULT 'PENDING',

# &#x20;   request\_date TIMESTAMP DEFAULT CURRENT\_TIMESTAMP,

# &#x20;   CONSTRAINT fk\_request\_user FOREIGN KEY (user\_id) REFERENCES users(user\_id)

# &#x20;       ON UPDATE CASCADE ON DELETE RESTRICT

# );

# ```

# 

# \### 3. Configure the database connection

# Edit `app/db.py` and set your own MySQL credentials:

# ```python

# mysql.connector.connect(

# &#x20;   host="localhost",

# &#x20;   user="root",

# &#x20;   password="your\_password",

# &#x20;   database="ev\_battery\_management"

# )

# ```

# 

# \### 4. Run the app

# ```bash

# python run.py

# ```

# Open http://127.0.0.1:5000 in your browser.

# 

# \## Usage

# 

# 1\. Open the site and choose \*\*Admin\*\* or \*\*User\*\*.

# 2\. Register an account (admins and owners use separate registration pages).

# 3\. \*\*Admin:\*\* add battery models and batteries, record health readings, and handle registration requests.

# 4\. \*\*Owner:\*\* enter a battery's serial number to claim it, then track its health from your dashboard.

# 

# \## Roadmap

# 

# The schema already models the full battery lifecycle. Planned next steps:

# \- Routes and UI for charging sessions, faults and maintenance records

# \- Technician and Recycler roles

# \- Second-life and recycling workflows

# \- Analytics charts (SOH degradation, fault severity breakdown)

# \- Move database credentials to environment variables

# 

# \## License

# 

# Developed for educational purposes as a class project.

