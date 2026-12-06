# ==============================================================================
# Project Title : MandiMitra - Local Market Price Information System
# Description   : A Python and SQLite desktop application for managing
#                 agricultural commodities, local mandis, daily price records,
#                 and cross-mandi price comparisons.
# ==============================================================================

import sqlite3                  # Built-in library for SQLite database operations
import tkinter as tk            # Core GUI toolkit for desktop interface
from tkinter import ttk, messagebox  # Themed widgets and pop-up alert dialogs
from datetime import date       # Date utilities for ISO date handling & validation

# Database file path for persistent local storage
DB = 'mandimitra.db'


def validate_price_input(price_date_str, min_str, max_str, modal_str):
    """Validate ISO date (YYYY-MM-DD) and price bounds (0 <= Min <= Modal <= Max)."""
    cleaned_date = price_date_str.strip()
    date.fromisoformat(cleaned_date)
    min_p, max_p, modal_p = map(float, (min_str, max_str, modal_str))
    if min(min_p, max_p, modal_p) < 0 or min_p > max_p or not (min_p <= modal_p <= max_p):
        raise ValueError('Prices must be non-negative and satisfy Min <= Modal <= Max.')
    return cleaned_date, min_p, max_p, modal_p


class Database:
    """Handles all SQLite database connections, schema setup, and CRUD queries."""

    def __init__(self, db_path=DB):
        # Establish database connection and enforce foreign key constraints
        self.conn = sqlite3.connect(db_path)
        self.conn.execute('PRAGMA foreign_keys=ON')

        # Create tables for commodities, local mandis, and daily price records
        self.conn.executescript('''
        CREATE TABLE IF NOT EXISTS commodities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            unit TEXT NOT NULL DEFAULT 'quintal'
        );
        CREATE TABLE IF NOT EXISTS mandis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            location TEXT NOT NULL,
            UNIQUE(name, location)
        );
        CREATE TABLE IF NOT EXISTS prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            commodity_id INTEGER NOT NULL REFERENCES commodities(id),
            mandi_id INTEGER NOT NULL REFERENCES mandis(id),
            price_date TEXT NOT NULL,
            min_price REAL NOT NULL,
            max_price REAL NOT NULL,
            modal_price REAL NOT NULL,
            notes TEXT DEFAULT '',
            UNIQUE(commodity_id, mandi_id, price_date)
        );
        ''')
        self.conn.commit()

    def commodities(self):
        """Fetch all registered commodities sorted alphabetically by name."""
        return self.conn.execute(
            'SELECT id, name, unit FROM commodities ORDER BY name'
        ).fetchall()

    def mandis(self):
        """Fetch all registered mandis sorted alphabetically by name."""
        return self.conn.execute(
            'SELECT id, name, location FROM mandis ORDER BY name'
        ).fetchall()

    def add_commodity(self, name, unit):
        """Insert a new commodity record into the database."""
        self.conn.execute(
            'INSERT INTO commodities(name, unit) VALUES (?, ?)',
            (name, unit)
        )
        self.conn.commit()

    def delete_commodity(self, commodity_id):
        """Delete a commodity by its ID (fails if referenced in prices)."""
        self.conn.execute('DELETE FROM commodities WHERE id=?', (commodity_id,))
        self.conn.commit()

    def add_mandi(self, name, location):
        """Insert a new local mandi and its location into the database."""
        self.conn.execute(
            'INSERT INTO mandis(name, location) VALUES (?, ?)',
            (name, location)
        )
        self.conn.commit()

    def delete_mandi(self, mandi_id):
        """Delete a mandi by its ID (fails if referenced in prices)."""
        self.conn.execute('DELETE FROM mandis WHERE id=?', (mandi_id,))
        self.conn.commit()

    def add_price(self, commodity_id, mandi_id, price_date, min_p, max_p, modal_p, note):
        """Insert or update a daily price entry for a given commodity and mandi."""
        query = '''
        INSERT OR REPLACE INTO prices
        (commodity_id, mandi_id, price_date, min_price, max_price, modal_price, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        '''
        self.conn.execute(
            query, (commodity_id, mandi_id, price_date, min_p, max_p, modal_p, note)
        )
        self.conn.commit()

    def prices(self, search=''):
        """Retrieve price records matching the optional search keyword."""
        query = '''
        SELECT p.id, c.name, m.name, m.location, p.price_date,
               p.min_price, p.max_price, p.modal_price, p.notes
        FROM prices p
        JOIN commodities c ON c.id = p.commodity_id
        JOIN mandis m ON m.id = p.mandi_id
        WHERE c.name LIKE ? OR m.name LIKE ? OR m.location LIKE ? OR p.price_date LIKE ?
        ORDER BY p.price_date DESC, c.name, m.name
        '''
        pattern = f'%{search}%'
        return self.conn.execute(
            query, (pattern, pattern, pattern, pattern)
        ).fetchall()

    def delete_price(self, price_id):
        """Delete a specific price record by its ID."""
        self.conn.execute('DELETE FROM prices WHERE id=?', (price_id,))
        self.conn.commit()

    def comparison(self, commodity):
        """Fetch price records across all mandis for a selected commodity."""
        query = '''
        SELECT m.name, m.location, p.price_date, p.min_price, p.max_price, p.modal_price
        FROM prices p
        JOIN commodities c ON c.id = p.commodity_id
        JOIN mandis m ON m.id = p.mandi_id
        WHERE c.name = ?
        ORDER BY p.price_date DESC, m.name
        '''
        return self.conn.execute(query, (commodity,)).fetchall()


class App(tk.Tk):
    """Main Tkinter GUI Application for MandiMitra."""

    def __init__(self):
        super().__init__()
        # Configure main window title and dimensions
        self.title('MandiMitra - Local Market Price Information System')
        self.geometry('1100x720')
        self.minsize(900, 600)

        # Initialize database controller and UI theme
        self.db = Database()
        self.style = ttk.Style(self)
        try:
            self.style.theme_use('clam')
        except tk.TclError:
            pass

        self.style.configure('Treeview', rowheight=27)
        self.style.configure('Title.TLabel', font=('Segoe UI', 17, 'bold'))

        # Build top banner and tabbed navigation notebook
        self.header()
        tabs = ttk.Notebook(self)
        tabs.pack(fill='both', expand=True, padx=10, pady=10)

        # Create individual frames for each functional module
        self.tab_c = ttk.Frame(tabs)
        self.tab_m = ttk.Frame(tabs)
        self.tab_p = ttk.Frame(tabs)
        self.tab_s = ttk.Frame(tabs)

        tabs.add(self.tab_c, text='Commodities')
        tabs.add(self.tab_m, text='Mandis')
        tabs.add(self.tab_p, text='Price Records')
        tabs.add(self.tab_s, text='Search & Compare')

        # Populate all four module tabs
        self.build_commodities()
        self.build_mandis()
        self.build_prices()
        self.build_search()

        # Ensure clean database shutdown when window closes
        self.protocol('WM_DELETE_WINDOW', self.close)

    def header(self):
        """Render the green application title banner at the top of the window."""
        banner = tk.Frame(self, bg='#236b45')
        banner.pack(fill='x')
        tk.Label(
            banner, text='🌾 MandiMitra', font=('Segoe UI', 22, 'bold'),
            bg='#236b45', fg='white'
        ).pack(anchor='w', padx=18, pady=(12, 2))
        tk.Label(
            banner, text='Local Market Price Information System',
            font=('Segoe UI', 11), bg='#236b45', fg='#e2f4e8'
        ).pack(anchor='w', padx=20, pady=(0, 12))

    def tree(self, parent, cols, heads, widths):
        """Helper method to create a scrollable Treeview table widget."""
        wrap = ttk.Frame(parent)
        wrap.pack(fill='both', expand=True, padx=10, pady=8)
        table = ttk.Treeview(wrap, columns=cols, show='headings')
        for col, head, width in zip(cols, heads, widths):
            table.heading(col, text=head)
            table.column(col, width=width, anchor='center')
        scrollbar_y = ttk.Scrollbar(wrap, orient='vertical', command=table.yview)
        table.configure(yscrollcommand=scrollbar_y.set)
        table.pack(side='left', fill='both', expand=True)
        scrollbar_y.pack(side='right', fill='y')
        return table

    # -------------------- COMMODITIES TAB --------------------
    def build_commodities(self):
        """Create input form and table view for managing agricultural commodities."""
        frame = ttk.LabelFrame(self.tab_c, text='Add Commodity')
        frame.pack(fill='x', padx=10, pady=10)

        self.cn = tk.StringVar()
        self.cu = tk.StringVar(value='quintal')

        ttk.Label(frame, text='Commodity name').grid(row=0, column=0, padx=5, pady=8)
        ttk.Entry(frame, textvariable=self.cn, width=22).grid(row=0, column=1, padx=5)
        ttk.Label(frame, text='Unit').grid(row=0, column=2, padx=5)
        ttk.Entry(frame, textvariable=self.cu, width=15).grid(row=0, column=3, padx=5)
        ttk.Button(frame, text='Add', command=self.add_commodity).grid(row=0, column=4, padx=8)
        ttk.Button(frame, text='Delete selected', command=self.del_commodity).grid(row=0, column=5, padx=8)

        self.ct = self.tree(
            self.tab_c, ('id', 'name', 'unit'), ('ID', 'Commodity', 'Unit'), (70, 350, 180)
        )
        self.refresh_commodities()

    def refresh_commodities(self):
        """Reload commodity rows into the table and update dropdown menus."""
        self.ct.delete(*self.ct.get_children())
        for item in self.db.commodities():
            self.ct.insert('', 'end', values=item)
        if hasattr(self, 'pc'):
            self.pc['values'] = [x[1] for x in self.db.commodities()]
        if hasattr(self, 'sc'):
            self.sc['values'] = [x[1] for x in self.db.commodities()]

    def add_commodity(self):
        """Validate and save a new commodity entry."""
        name = self.cn.get().strip()
        unit = self.cu.get().strip()
        if not name or not unit:
            messagebox.showwarning('Missing data', 'Enter commodity name and unit.')
            return
        try:
            self.db.add_commodity(name.title(), unit)
        except sqlite3.IntegrityError:
            messagebox.showerror('Duplicate', 'This commodity already exists.')
            return
        self.cn.set('')
        self.refresh_commodities()
        self.refresh_prices()

    def del_commodity(self):
        """Delete the currently selected commodity if it has no linked price records."""
        selected = self.ct.selection()
        if not selected:
            messagebox.showinfo('Select', 'Select a commodity first.')
            return
        commodity_id = self.ct.item(selected[0])['values'][0]
        try:
            self.db.delete_commodity(commodity_id)
        except sqlite3.IntegrityError:
            messagebox.showerror(
                'Cannot delete',
                'This commodity has price records. Delete those records first.'
            )
            return
        self.refresh_commodities()

    # -------------------- MANDIS TAB --------------------
    def build_mandis(self):
        """Create input form and table view for managing local mandis."""
        frame = ttk.LabelFrame(self.tab_m, text='Add Local Mandi')
        frame.pack(fill='x', padx=10, pady=10)

        self.mn = tk.StringVar()
        self.ml = tk.StringVar()

        ttk.Label(frame, text='Mandi name').grid(row=0, column=0, padx=5, pady=8)
        ttk.Entry(frame, textvariable=self.mn, width=24).grid(row=0, column=1, padx=5)
        ttk.Label(frame, text='Location').grid(row=0, column=2, padx=5)
        ttk.Entry(frame, textvariable=self.ml, width=24).grid(row=0, column=3, padx=5)
        ttk.Button(frame, text='Add Mandi', command=self.add_mandi).grid(row=0, column=4, padx=8)
        ttk.Button(frame, text='Delete selected', command=self.del_mandi).grid(row=0, column=5, padx=8)

        self.mt = self.tree(
            self.tab_m, ('id', 'name', 'location'), ('ID', 'Mandi', 'Location'), (70, 350, 300)
        )
        self.refresh_mandis()

    def refresh_mandis(self):
        """Reload mandi rows into the table and update the price-entry mandi selector."""
        self.mt.delete(*self.mt.get_children())
        for item in self.db.mandis():
            self.mt.insert('', 'end', values=item)
        if hasattr(self, 'pm'):
            self.pm['values'] = [f'{x[0]} | {x[1]} ({x[2]})' for x in self.db.mandis()]

    def add_mandi(self):
        """Validate and save a new local mandi entry."""
        name = self.mn.get().strip()
        location = self.ml.get().strip()
        if not name or not location:
            messagebox.showwarning('Missing data', 'Enter mandi name and location.')
            return
        try:
            self.db.add_mandi(name.title(), location.title())
        except sqlite3.IntegrityError:
            messagebox.showerror('Duplicate', 'This mandi/location already exists.')
            return
        self.mn.set('')
        self.ml.set('')
        self.refresh_mandis()
        self.refresh_prices()

    def del_mandi(self):
        """Delete the currently selected mandi if it has no linked price records."""
        selected = self.mt.selection()
        if not selected:
            messagebox.showinfo('Select', 'Select a mandi first.')
            return
        mandi_id = self.mt.item(selected[0])['values'][0]
        try:
            self.db.delete_mandi(mandi_id)
        except sqlite3.IntegrityError:
            messagebox.showerror(
                'Cannot delete',
                'This mandi has price records. Delete those records first.'
            )
            return
        self.refresh_mandis()

    # -------------------- PRICE RECORDS TAB --------------------
    def build_prices(self):
        """Create input form and table view for recording daily market prices."""
        frame = ttk.LabelFrame(self.tab_p, text='Enter Daily Market Price')
        frame.pack(fill='x', padx=10, pady=10)

        self.pv = {k: tk.StringVar() for k in ('date', 'min', 'max', 'modal', 'note')}
        self.pv['date'].set(date.today().isoformat())

        self.pc = ttk.Combobox(frame, state='readonly', width=18)
        self.pm = ttk.Combobox(frame, state='readonly', width=30)

        ttk.Label(frame, text='Commodity').grid(row=0, column=0, padx=5, pady=5)
        self.pc.grid(row=0, column=1, padx=5)
        ttk.Label(frame, text='Mandi').grid(row=0, column=2, padx=5)
        self.pm.grid(row=0, column=3, padx=5)

        fields = (
            ('Date YYYY-MM-DD', 'date', 12),
            ('Minimum', 'min', 9),
            ('Maximum', 'max', 9),
            ('Modal', 'modal', 9),
            ('Note', 'note', 20),
        )
        for col, (label, key, width) in enumerate(fields):
            ttk.Label(frame, text=label).grid(row=1, column=col * 2, padx=4, pady=5)
            ttk.Entry(frame, textvariable=self.pv[key], width=width).grid(
                row=1, column=col * 2 + 1, padx=4
            )

        ttk.Button(frame, text='Save Price', command=self.add_price).grid(row=2, column=0, padx=5, pady=8)
        ttk.Button(frame, text='Delete selected record', command=self.del_price).grid(
            row=2, column=1, padx=5, pady=8
        )

        cols = ('id', 'commodity', 'mandi', 'location', 'date', 'min', 'max', 'modal', 'note')
        heads = ('ID', 'Commodity', 'Mandi', 'Location', 'Date', 'Min', 'Max', 'Modal', 'Note')
        widths = (45, 120, 130, 130, 110, 80, 80, 80, 180)
        self.pt = self.tree(self.tab_p, cols, heads, widths)
        self.refresh_prices()

    def refresh_prices(self, search=''):
        """Reload daily price records into the Price Records table."""
        if hasattr(self, 'pt'):
            self.pt.delete(*self.pt.get_children())
            for item in self.db.prices(search):
                self.pt.insert('', 'end', values=item)

    def add_price(self):
        """Validate date and price bounds (Min <= Modal <= Max) before saving."""
        commodities = self.db.commodities()
        mandis = self.db.mandis()
        ctext = self.pc.get()
        mtext = self.pm.get()

        if not ctext or not mtext:
            messagebox.showwarning('Missing data', 'Add/select a commodity and mandi first.')
            return

        c_id = next((x[0] for x in commodities if x[1] == ctext), None)
        m_id = next((x[0] for x in mandis if mtext.startswith(f'{x[0]} | ')), None)

        try:
            price_date, min_p, max_p, modal_p = validate_price_input(
                self.pv['date'].get(),
                self.pv['min'].get(),
                self.pv['max'].get(),
                self.pv['modal'].get(),
            )
        except ValueError:
            messagebox.showerror(
                'Invalid input',
                'Enter a valid date and prices. Ensure Min <= Modal <= Max and prices are non-negative.'
            )
            return

        self.db.add_price(
            c_id, m_id, price_date, min_p, max_p, modal_p, self.pv['note'].get().strip()
        )
        self.refresh_prices()
        self.refresh_search()
        for k in ('min', 'max', 'modal', 'note'):
            self.pv[k].set('')

    def del_price(self):
        """Remove the selected price entry from the database."""
        selected = self.pt.selection()
        if not selected:
            messagebox.showinfo('Select', 'Select a price record first.')
            return
        self.db.delete_price(self.pt.item(selected[0])['values'][0])
        self.refresh_prices()
        self.refresh_search()

    # -------------------- SEARCH & COMPARE TAB --------------------
    def build_search(self):
        """Create search bar and cross-mandi comparison panel."""
        frame = ttk.LabelFrame(self.tab_s, text='Search market records')
        frame.pack(fill='x', padx=10, pady=10)

        self.q = tk.StringVar()
        ttk.Label(frame, text='Search commodity, mandi, location or date').pack(side='left', padx=6)
        ttk.Entry(frame, textvariable=self.q, width=30).pack(side='left', padx=6)
        ttk.Button(frame, text='Search', command=self.refresh_search).pack(side='left', padx=5)
        ttk.Button(
            frame, text='Show all',
            command=lambda: self.q.set('') or self.refresh_search()
        ).pack(side='left', padx=5)

        cols = ('commodity', 'mandi', 'location', 'date', 'min', 'max', 'modal', 'note')
        heads = ('Commodity', 'Mandi', 'Location', 'Date', 'Min', 'Max', 'Modal', 'Note')
        widths = (140, 140, 140, 110, 90, 90, 90, 200)
        self.st = self.tree(self.tab_s, cols, heads, widths)

        comp_frame = ttk.LabelFrame(self.tab_s, text='Compare prices for a commodity')
        comp_frame.pack(fill='x', padx=10, pady=8)
        self.sc = ttk.Combobox(comp_frame, state='readonly', width=24)
        self.sc.pack(side='left', padx=6, pady=8)
        ttk.Button(comp_frame, text='Compare across mandis', command=self.compare).pack(
            side='left', padx=6
        )

    def refresh_search(self):
        """Filter and display market records matching the search query."""
        if not hasattr(self, 'st'):
            return
        self.st.delete(*self.st.get_children())
        for item in self.db.prices(self.q.get().strip()):
            self.st.insert('', 'end', values=item[1:])

    def compare(self):
        """Display side-by-side prices across mandis for the selected commodity."""
        commodity_name = self.sc.get()
        if not commodity_name:
            messagebox.showwarning('Select', 'Select a commodity to compare.')
            return
        self.st.delete(*self.st.get_children())
        for item in self.db.comparison(commodity_name):
            self.st.insert('', 'end', values=(commodity_name, *item, 'Comparison'))

    def close(self):
        """Close database connection gracefully and destroy GUI window."""
        self.db.conn.close()
        self.destroy()


# Application Entry Point
if __name__ == '__main__':
    App().mainloop()
