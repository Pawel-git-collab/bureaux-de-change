import tkinter as tk
from tkinter import messagebox, ttk
import requests
import sqlite3
from datetime import datetime

NBP_GOLD_ENDPOINT = "https://api.nbp.pl/api/cenyzlota"


# --------------------- DATABASE SETUP --------------------- #
def init_db():
    conn = sqlite3.connect("exchange.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT,
            grams REAL,
            price_per_gram REAL,
            total_pln REAL,
            date_time TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_transaction(t_type, grams, price_per_gram, total_pln):
    conn = sqlite3.connect("exchange.db")
    c = conn.cursor()
    c.execute("""
        INSERT INTO transactions (type, grams, price_per_gram, total_pln, date_time)
        VALUES (?, ?, ?, ?, ?)
    """, (t_type, grams, price_per_gram, total_pln, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()


def get_exchange_result():
    conn = sqlite3.connect("exchange.db")
    c = conn.cursor()
    c.execute("SELECT COALESCE(SUM(total_pln), 0) FROM transactions WHERE type='Sprzedaż'")
    total_sell = c.fetchone()[0]
    c.execute("SELECT COALESCE(SUM(total_pln), 0) FROM transactions WHERE type='Kupno'")
    total_buy = c.fetchone()[0]
    conn.close()
    result = total_sell - total_buy
    return total_sell, total_buy, result


def get_inventory():
    conn = sqlite3.connect("exchange.db")
    c = conn.cursor()
    c.execute("SELECT COALESCE(SUM(grams), 0) FROM transactions WHERE type='Kupno'")
    total_buy = c.fetchone()[0]
    c.execute("SELECT COALESCE(SUM(grams), 0) FROM transactions WHERE type='Sprzedaż'")
    total_sell = c.fetchone()[0]
    conn.close()
    available = total_buy - total_sell
    return total_buy, total_sell, available


# --------------------- API FUNCTION --------------------- #
def fetch_gold_price():
    try:
        resp = requests.get(NBP_GOLD_ENDPOINT, headers={"Accept": "application/json"})
        resp.raise_for_status()
        data = resp.json()
        return data[0]["cena"]
    except Exception as e:
        messagebox.showerror("Błąd", f"Nie udało się pobrać ceny złota:\n{e}")
        return None


# --------------------- MAIN APP --------------------- #
class BureauDeChange:
    def __init__(self, root):
        self.root = root
        root.title("💰 Kantor złota (Złoto/PLN)")
        root.geometry("900x700")
        root.minsize(700, 600)

        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        self.price_pln = None
        self.buy_price = None
        self.sell_price = None

        main = tk.Frame(root, padx=15, pady=15)
        main.grid(row=0, column=0, sticky="nsew")

        for i in range(12):
            main.rowconfigure(i, weight=0)
        main.rowconfigure(11, weight=1)
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=1)

        tk.Label(main, text="Obecna cena złota (PLN / g):", font=("Arial", 11, "bold")).grid(row=0, column=0,
                                                                                              sticky="w")
        self.lbl_price = tk.Label(main, text="(loading…)", font=("Arial", 11))
        self.lbl_price.grid(row=0, column=1, sticky="ew")

        tk.Label(main, text="Cena zakupu (+1%):", font=("Arial", 11, "bold")).grid(row=1, column=0, sticky="w")
        self.lbl_buy = tk.Label(main, text="-", font=("Arial", 11), fg="green")
        self.lbl_buy.grid(row=1, column=1, sticky="ew")

        tk.Label(main, text="Cena sprzedaży (–1%):", font=("Arial", 11, "bold")).grid(row=2, column=0, sticky="w")
        self.lbl_sell = tk.Label(main, text="-", font=("Arial", 11), fg="red")
        self.lbl_sell.grid(row=2, column=1, sticky="ew")

        tk.Label(main, text="Kwota za ile chcesz kupić złoto w PLN:").grid(row=3, column=0, sticky="w", pady=(15, 0))
        self.entry_pln = tk.Entry(main)
        self.entry_pln.grid(row=3, column=1, sticky="ew", padx=(0, 10))

        tk.Label(main, text="Waga złota w gramach:").grid(row=4, column=0, sticky="w")
        self.entry_gold = tk.Entry(main)
        self.entry_gold.grid(row=4, column=1, sticky="ew", padx=(0, 10))

        btn_frame = tk.Frame(main)
        btn_frame.grid(row=5, column=0, columnspan=2, pady=15, sticky="ew")
        btn_frame.columnconfigure((0, 1, 2), weight=1)
        tk.Button(btn_frame, text="PLN → Złoto", command=self.pln_to_gold).grid(row=0, column=0, padx=5, sticky="ew")
        tk.Button(btn_frame, text="Złoto → PLN", command=self.gold_to_pln).grid(row=0, column=1, padx=5, sticky="ew")
        tk.Button(btn_frame, text="Odśwież", command=self.refresh_price).grid(row=0, column=2, padx=5, sticky="ew")

        action_frame = tk.Frame(main)
        action_frame.grid(row=6, column=0, columnspan=2, pady=10, sticky="ew")
        action_frame.columnconfigure((0, 1), weight=1)
        tk.Button(action_frame, text="💵 Kup Złoto", bg="#b3ffb3", command=self.buy_gold).grid(row=0, column=0, padx=5,
                                                                                             sticky="ew")
        tk.Button(action_frame, text="💸 Sprzedaj Złoto", bg="#ffb3b3", command=self.sell_gold).grid(row=0, column=1, padx=5,
                                                                                               sticky="ew")

        summary_frame = tk.Frame(main)
        summary_frame.grid(row=7, column=0, columnspan=2, pady=5, sticky="ew")
        summary_frame.columnconfigure((0, 1, 2), weight=1)
        tk.Button(summary_frame, text="📦 Sprawdź zapasy  ", command=self.show_inventory).grid(row=0, column=0, padx=5,
                                                                                             sticky="ew")
        tk.Button(summary_frame, text="📜 Podgląd Transakcji", command=self.show_transactions).grid(row=0, column=1,
                                                                                                  padx=5, sticky="ew")
        tk.Button(summary_frame, text="📈 Wyniki Inwestycji", command=self.show_result).grid(row=0, column=2, padx=5,
                                                                                      sticky="ew")

        preview_label = tk.Label(main, text="Ostatnie transakcje", font=("Arial", 12, "bold"), fg="#004d66")
        preview_label.grid(row=8, column=0, columnspan=2, pady=(20, 5), sticky="w")

        self.preview_frame = tk.Frame(main)
        self.preview_frame.grid(row=9, column=0, columnspan=2, sticky="nsew", pady=(0, 10))

        main.rowconfigure(9, weight=1)

        self.setup_preview_table()

        self.refresh_price()
        self.load_preview_data()

    def refresh_price(self):
        price = fetch_gold_price()
        if price:
            self.price_pln = price
            self.buy_price = price * 1.01
            self.sell_price = price * 0.99
            self.lbl_price.config(text=f"{price:.2f} PLN/g")
            self.lbl_buy.config(text=f"{self.buy_price:.2f} PLN/g")
            self.lbl_sell.config(text=f"{self.sell_price:.2f} PLN/g")

    # ----------------- PREVIEW TABLE ----------------- #
    def setup_preview_table(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Preview.Treeview",
                        background="#ffffff",
                        foreground="black",
                        rowheight=25,
                        fieldbackground="#ffffff",
                        font=("Arial", 10))
        style.configure("Preview.Treeview.Heading",
                        font=("Arial", 10, "bold"),
                        background="#004d66",
                        foreground="white")
        style.map("Preview.Treeview", background=[("selected", "#b3e6ff")])

        tree_scroll_y = tk.Scrollbar(self.preview_frame, orient="vertical")
        tree_scroll_y.pack(side="right", fill="y")

        self.tree = ttk.Treeview(
            self.preview_frame,
            columns=("ID", "Typ", "Ilość", "Cena", "Wartość", "Data"),
            show="headings",
            style="Preview.Treeview",
            yscrollcommand=tree_scroll_y.set
        )
        tree_scroll_y.config(command=self.tree.yview)

        for col, width in [("ID", 40), ("Typ", 80), ("Ilość", 100), ("Cena", 120), ("Wartość", 120), ("Data", 200)]:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor="center")

        self.tree.tag_configure("odd", background="#f2f9ff")
        self.tree.tag_configure("even", background="#ffffff")

        self.tree.pack(fill="both", expand=True)

    def load_preview_data(self):
        self.tree.delete(*self.tree.get_children())
        conn = sqlite3.connect("exchange.db")
        c = conn.cursor()
        c.execute("SELECT * FROM transactions ORDER BY id DESC LIMIT 10")

        rows = c.fetchall()
        conn.close()
        for idx, row in enumerate(rows):
            tag = "even" if idx % 2 == 0 else "odd"
            self.tree.insert("", "end", values=row, tags=(tag,))

    def pln_to_gold(self):
        if not self.price_pln:
            return messagebox.showinfo("Info", "Proszę najpierw odświeżyć cenę.")
        try:
            pln = float(self.entry_pln.get().replace(",", "."))
            grams = pln / self.price_pln
            self.entry_gold.delete(0, tk.END)
            self.entry_gold.insert(0, f"{grams:.6f}")
        except ValueError:
            messagebox.showerror("Błąd", "Nieprawidłowa kwota w PLN")

    def gold_to_pln(self):
        if not self.price_pln:
            return messagebox.showinfo("Info", "Proszę najpierw odświeżyć cenę.")
        try:
            grams = float(self.entry_gold.get().replace(",", "."))
            pln = grams * self.price_pln
            self.entry_pln.delete(0, tk.END)
            self.entry_pln.insert(0, f"{pln:.2f}")
        except ValueError:
            messagebox.showerror("Błąd", "Nieprawidłowa ilość złota")

    def buy_gold(self):
        if not self.buy_price:
            return messagebox.showinfo("Info", "Brak danych o cenach.")
        try:
            grams = float(self.entry_gold.get().replace(",", "."))
            total_cost = grams * self.buy_price
            save_transaction("Kupno", grams, self.buy_price, total_cost)
            self.load_preview_data()
            messagebox.showinfo("Kupiłeś Złoto", f"Kupiłeś {grams:.4f} g za {total_cost:.2f} PLN (+1%)")
        except ValueError:
            messagebox.showerror("Błąd", "Wprowadź prawidłową kwotę złota.")

    def sell_gold(self):
        if not self.sell_price:
            return messagebox.showinfo("Info", "Brak danych o cenach.")
        try:
            grams = float(self.entry_gold.get().replace(",", "."))
            total_buy, total_sell, available = get_inventory()
            if grams > available:
                messagebox.showwarning("Brak złota!",
                                       f"Nie możesz sprzedaż {grams:.4f} g.\nDostępne: {available:.4f} g")
                return
            total_revenue = grams * self.sell_price
            save_transaction("Sprzedaż", grams, self.sell_price, total_revenue)
            self.load_preview_data()
            messagebox.showinfo("Sprzedałeś Złoto", f"Sprzedałeś {grams:.4f} g za {total_revenue:.2f} PLN (–1%)")
        except ValueError:
            messagebox.showerror("Błąd", "Wprowadź prawidłową kwotę złota.")

    def show_inventory(self):
        total_buy, total_sell, available = get_inventory()
        messagebox.showinfo("Sprawdź zapasy",
                            f"🏦 Kupiłeś: {total_buy:.4f} g\n💸 Sprzedałeś: {total_sell:.4f} g\n📦 Ilość Złota: {available:.4f} g")

    def show_result(self):
        total_sell, total_buy, result = get_exchange_result()
        messagebox.showinfo("Wyniki",
                            f"📊 Sprzedaż: {total_sell:.2f} PLN\n🛒 Kupno: {total_buy:.2f} PLN\n💰 Zysk/Strata: {result:.2f} PLN")

    def show_transactions(self):
        self._show_fancy_transaction_window()

    # ----------------- MAIN TABLE OF HISTORY ----------------- #
    def _show_fancy_transaction_window(self):
        win = tk.Toplevel(self.root)
        win.title("Historia Transakcji")
        win.geometry("900x500")
        win.configure(bg="#f7f7f7")
        header = tk.Frame(win, bg="#004d66", height=60)
        header.pack(fill="x")
        tk.Label(header, text="💼 Historia Transakcji", fg="white", bg="#004d66", font=("Arial", 16, "bold")).pack(
            pady=10)
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Custom.Treeview", background="#ffffff", foreground="black", rowheight=25,
                        fieldbackground="#ffffff", font=("Arial", 10))
        style.configure("Custom.Treeview.Heading", font=("Arial", 11, "bold"),
                        background="#004d66", foreground="white")
        style.map("Custom.Treeview", background=[("selected", "#b3e6ff")])
        frame = tk.Frame(win)
        frame.pack(fill="both", expand=True, padx=10, pady=10)
        tree_scroll_y = tk.Scrollbar(frame, orient="vertical")
        tree_scroll_x = tk.Scrollbar(frame, orient="horizontal")
        tree = ttk.Treeview(frame, columns=("ID", "Typ", "Ilość", "Cena", "Wartość", "Data"),
                            show="headings", yscrollcommand=tree_scroll_y.set,
                            xscrollcommand=tree_scroll_x.set, style="Custom.Treeview")
        tree_scroll_y.config(command=tree.yview)
        tree_scroll_x.config(command=tree.xview)
        tree_scroll_y.pack(side="right", fill="y")
        tree_scroll_x.pack(side="bottom", fill="x")
        for col, width in [("ID", 40), ("Typ", 80), ("Ilość", 100),
                           ("Cena", 120), ("Wartość", 120), ("Data", 180)]:
            tree.heading(col, text=col)
            tree.column(col, width=width, anchor="center")
        tree.pack(fill="both", expand=True)
        tree.tag_configure("oddrow", background="#e6f2ff")
        tree.tag_configure("evenrow", background="#ffffff")
        conn = sqlite3.connect("exchange.db")
        c = conn.cursor()
        c.execute("SELECT * FROM transactions ORDER BY id DESC")
        for idx, row in enumerate(c.fetchall()):
            tag = "evenrow" if idx % 2 == 0 else "oddrow"
            tree.insert("", tk.END, values=row, tags=(tag,))
        conn.close()


# --------------------- RUN APP --------------------- #
if __name__ == "__main__":
    init_db()
    root = tk.Tk()
    BureauDeChange(root)
    root.mainloop()
