import sqlite3
import unittest

from mandimitra import Database, validate_price_input


class TestMandiMitra(unittest.TestCase):
    """Unit and validation tests matching Test Cases TC-01 through TC-08."""

    def setUp(self):
        self.db = Database(':memory:')

    def tearDown(self):
        self.db.conn.close()

    def test_tc01_add_commodity(self):
        """TC-01: Add Commodity ('Wheat', 'quintal')."""
        self.db.add_commodity('Wheat', 'quintal')
        rows = self.db.commodities()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1:], ('Wheat', 'quintal'))

    def test_tc02_duplicate_commodity(self):
        """TC-02: Duplicate Commodity raises IntegrityError."""
        self.db.add_commodity('Wheat', 'quintal')
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.add_commodity('Wheat', 'quintal')

    def test_tc03_add_local_mandi(self):
        """TC-03: Add Local Mandi ('Niranjanpur Mandi', 'Dehradun')."""
        self.db.add_mandi('Niranjanpur Mandi', 'Dehradun')
        rows = self.db.mandis()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1:], ('Niranjanpur Mandi', 'Dehradun'))

    def test_tc04_fk_delete_protection(self):
        """TC-04: Foreign-key delete protection blocks deleting referenced commodity/mandi."""
        self.db.add_commodity('Wheat', 'quintal')
        self.db.add_mandi('Niranjanpur Mandi', 'Dehradun')
        c_id = self.db.commodities()[0][0]
        m_id = self.db.mandis()[0][0]
        self.db.add_price(c_id, m_id, '2026-11-29', 2200, 2500, 2350, 'Grade A')

        with self.assertRaises(sqlite3.IntegrityError):
            self.db.delete_commodity(c_id)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.delete_mandi(m_id)

    def test_tc05_valid_daily_price_and_search(self):
        """TC-05: Valid Daily Price saved and searchable."""
        self.db.add_commodity('Wheat', 'quintal')
        self.db.add_mandi('Niranjanpur Mandi', 'Dehradun')
        c_id = self.db.commodities()[0][0]
        m_id = self.db.mandis()[0][0]

        p_date, min_p, max_p, modal_p = validate_price_input('2026-11-29', '2200', '2500', '2350')
        self.db.add_price(c_id, m_id, p_date, min_p, max_p, modal_p, 'Fresh arrival')

        results = self.db.prices('Wheat')
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0][1:], ('Wheat', 'Niranjanpur Mandi', 'Dehradun', '2026-11-29', 2200.0, 2500.0, 2350.0, 'Fresh arrival'))

    def test_tc06_invalid_price_range(self):
        """TC-06: Invalid Price Range (Min=2600, Modal=2400, Max=2500) raises ValueError."""
        with self.assertRaises(ValueError):
            validate_price_input('2026-11-29', '2600', '2500', '2400')

    def test_tc07_invalid_date_format(self):
        """TC-07: Non-ISO Date Format ('29-11-2026') raises ValueError."""
        with self.assertRaises(ValueError):
            validate_price_input('29-11-2026', '2200', '2500', '2350')

    def test_tc08_cross_mandi_compare(self):
        """TC-08: Cross-Mandi Comparison returns prices across multiple mandis for a commodity."""
        self.db.add_commodity('Tomato', 'quintal')
        self.db.add_mandi('Niranjanpur Mandi', 'Dehradun')
        self.db.add_mandi('Azadpur Mandi', 'Delhi')
        c_id = self.db.commodities()[0][0]
        mandis = self.db.mandis()
        m1_id = next(m[0] for m in mandis if m[1] == 'Niranjanpur Mandi')
        m2_id = next(m[0] for m in mandis if m[1] == 'Azadpur Mandi')

        self.db.add_price(c_id, m1_id, '2026-11-29', 1500, 1900, 1700, '')
        self.db.add_price(c_id, m2_id, '2026-11-29', 1400, 1850, 1650, '')

        comp = self.db.comparison('Tomato')
        self.assertEqual(len(comp), 2)
        self.assertEqual([row[0] for row in comp], ['Azadpur Mandi', 'Niranjanpur Mandi'])


if __name__ == '__main__':
    unittest.main()
