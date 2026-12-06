# MandiMitra – Local Market Price Information System

A Python-based desktop application backed by SQLite designed to help farmers, traders, and consumers access, manage, search, and compare daily agricultural commodity prices across local mandis.

---

## Project Details

- **Submitted By:** Shrey Prakash (B.C.A. 3rd Semester, Section H, Roll No.: `UU2509000314`)
- **Institution:** Uttaranchal School of Computing Sciences (USCS), Uttaranchal University, Dehradun
- **Session:** 2026–27
- **Under the Supervision of:** Prof. Dr. Monisha Awasthi (Professor, USCS)

---

## Objectives

- Provide easy, centralized access to daily agricultural commodity prices across different local mandis.
- Enable farmers and traders to compare prices of the same commodity side-by-side across multiple mandis.
- Clearly display **Minimum**, **Maximum**, and **Modal** (prevailing) prices of agricultural products.
- Maintain organized, persistent historical records of daily commodity prices and mandi information.

---

## Key Features

1. **Commodities Management (`Commodities` Tab)**
   - Add agricultural commodities (e.g., Wheat, Rice, Tomato, Maize) with measurement units (`quintal`, `kg`, etc.).
   - View sorted commodity records and safely delete unreferenced commodities.
2. **Local Mandis Management (`Mandis` Tab)**
   - Register local mandis with their city/district location.
   - Maintain a unique directory of mandis with foreign-key deletion protection.
3. **Daily Price Records (`Price Records` Tab)**
   - Record daily minimum, maximum, and modal prices along with ISO 8601 date (`YYYY-MM-DD`) and optional quality/arrival notes.
   - Automatic validation ensures non-negative prices, `Min <= Modal <= Max`, and valid ISO date formatting.
   - Prevents duplicate daily records for the same commodity and mandi while supporting updates via `INSERT OR REPLACE`.
4. **Search & Cross-Mandi Comparison (`Search & Compare` Tab)**
   - Search historical market records instantly by commodity name, mandi name, location, or date.
   - Compare prices of a selected commodity side-by-side across all registered mandis.

---

## System Architecture & Database Schema

MandiMitra follows a modular three-tier object-oriented design in [`mandimitra.py`](mandimitra.py):

- **Presentation Layer (`App` class):** Built with Python `tkinter` and `ttk` (`Notebook` tabs, `LabelFrame` forms, and scrollable `Treeview` grids).
- **Application & Validation Layer (`validate_price_input` & form handlers):** Sanitizes inputs, verifies ISO dates (`YYYY-MM-DD`), enforces price range bounds (`0 <= Min <= Modal <= Max`), and synchronizes tab dropdowns.
- **Data Access Layer (`Database` class):** Manages embedded SQLite storage (`mandimitra.db`) with `PRAGMA foreign_keys = ON`.

### Database Tables

| Table | Columns | Constraints |
| :--- | :--- | :--- |
| `commodities` | `id`, `name`, `unit` | `id` PK AUTOINCREMENT, `name` UNIQUE NOT NULL, `unit` NOT NULL DEFAULT `'quintal'` |
| `mandis` | `id`, `name`, `location` | `id` PK AUTOINCREMENT, `UNIQUE(name, location)` |
| `prices` | `id`, `commodity_id`, `mandi_id`, `price_date`, `min_price`, `max_price`, `modal_price`, `notes` | Foreign keys to `commodities(id)` and `mandis(id)`, `UNIQUE(commodity_id, mandi_id, price_date)` |

---

## Hardware & Software Requirements

- **Operating System:** Windows 10/11, Ubuntu/Linux, or macOS
- **Python Version:** Python 3.10+ (with built-in `tkinter`, `ttk`, `sqlite3`, and `datetime`)
- **Processor / RAM:** Dual-core CPU (1.5 GHz+), 4 GB RAM minimum (8 GB recommended)
- **External Dependencies:** None (`requirements.txt` documents standard library usage)

---

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/shreyprakash695-collab/Mandimitra-local-price-system.git
cd Mandimitra-local-price-system
```

### 2. Run the Application

```bash
python mandimitra.py
```

Running the application automatically initializes the local SQLite database file (`mandimitra.db`) in the project directory.

### 3. Run Unit & Validation Tests

```bash
python -m unittest test_mandimitra.py -v
```

---

## Test Cases Covered

| Test ID | Scenario | Expected Behaviour |
| :--- | :--- | :--- |
| `TC-01` | Add Commodity | Saves commodity and displays it in the Commodities table |
| `TC-02` | Duplicate Commodity | Raises `sqlite3.IntegrityError` and blocks duplicate entries |
| `TC-03` | Add Local Mandi | Registers mandi and location in the database |
| `TC-04` | FK Delete Protection | Blocks deletion of commodities/mandis linked to price records |
| `TC-05` | Valid Daily Price | Validates and saves daily Min/Modal/Max prices |
| `TC-06` | Invalid Price Range | Rejects entries violating `Min <= Modal <= Max` |
| `TC-07` | Invalid Date Format | Rejects non-ISO dates (e.g., `29-11-2026`) |
| `TC-08` | Cross-Mandi Compare | Displays side-by-side prices for a commodity across mandis |

---

## Limitations & Future Scope

- **Current Limitations:** Single-machine local SQLite storage, manual price entry, desktop-only Tkinter UI, and tabular trend view.
- **Future Enhancements:**
  - Integration with official open datasets such as **AGMARKNET** and **e-NAM**.
  - Cloud-hosted REST API with responsive web and Android interfaces.
  - Price trend charts and forecasting (e.g., Matplotlib/Chart.js).
  - Hindi and regional language localization.
  - Automated SMS/WhatsApp price alerts.
