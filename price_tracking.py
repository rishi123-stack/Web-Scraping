import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading, time, json, csv
from bs4 import BeautifulSoup
import requests
import matplotlib.pyplot as plt
from plyer import notification

def get_amazon_price(url):
    headers = {'User-Agent': 'Mozilla/5.0'}
    page = requests.get(url, headers=headers, timeout=10)
    soup = BeautifulSoup(page.content, 'html.parser')
    title = soup.find(id='productTitle')
    price = soup.find('span', {'class': 'a-price-whole'})
    if not title or not price:
        return None, None
    price_text = price.get_text().replace(',', '').replace('₹', '').strip()
    try:
        return title.get_text(strip=True), float(price_text)
    except:
        return title.get_text(strip=True), None

def get_flipkart_price(url):
    headers = {'User-Agent': 'Mozilla/5.0'}
    page = requests.get(url, headers=headers, timeout=10)
    soup = BeautifulSoup(page.text, 'html.parser')
    title = soup.find('span', {'class': 'B_NuCI'})
    price = soup.find('div', {'class': '_30jeq3'})
    if not title or not price:
        return None, None
    price_text = price.get_text().replace('₹', '').replace(',', '').strip()
    try:
        return title.get_text(strip=True), float(price_text)
    except:
        return title.get_text(strip=True), None

def play_sound():
    try:
        import winsound
        winsound.Beep(800, 500)
    except:
        pass

class PriceTrackerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Price Tracker Pro")
        self.geometry("1200x750")
        self.configure(bg="black")

        self.products = []
        self.checking = False
        self.current_user = None
        self.notifications_enabled = True
        self.sound_enabled = True
        self.theme = "dark"

        self.style = ttk.Style(self)
        self.apply_theme()

        self.load_data()

        self.content_frame = None
        self.table = None

        self.show_login()

    def apply_theme(self):
        if self.theme == "dark":
            bg, fg = "black", "white"
        else:
            bg, fg = "white", "black"

        self.configure(bg=bg)
        try:
            self.style.theme_use("clam")
        except Exception:
            pass
        self.style.configure("TLabel", background=bg, foreground=fg, font=("Poppins", 11))
        self.style.configure("TButton", background="#00ADB5", foreground="white", font=("Poppins", 10, "bold"))
        self.style.configure("Treeview", background=bg, fieldbackground=bg, foreground=fg)
        self.style.configure("Treeview.Heading", background="#00ADB5", foreground="white")

    def show_login(self):
        self.clear_all()
        frame = tk.Frame(self, bg="black")
        frame.pack(expand=True, fill="both")

        tk.Label(frame, text="🔐 Price Tracker Pro", font=("Poppins", 24, "bold"), fg="#00ADB5", bg="black").pack(pady=20)
        tk.Label(frame, text="Username:", fg="white", bg="black").pack()
        username = ttk.Entry(frame, width=25)
        username.pack(pady=5)
        tk.Label(frame, text="Password:", fg="white", bg="black").pack()
        password = ttk.Entry(frame, width=25, show="*")
        password.pack(pady=5)

        def login():
            if username.get() and password.get():
                self.current_user = username.get()
                self.show_main()
            else:
                messagebox.showwarning("Login Failed", "Enter username and password")

        ttk.Button(frame, text="Login", command=login).pack(pady=15)

    def show_main(self):
        self.clear_all()
        self.sidebar = tk.Frame(self, bg="#0f0f0f", width=200)
        self.sidebar.pack(side="left", fill="y")
        self.content_frame = tk.Frame(self, bg="black")
        self.content_frame.pack(side="right", fill="both", expand=True)

        tk.Label(self.sidebar, text=f"👤 {self.current_user}", bg="#0f0f0f", fg="#00ADB5",
                 font=("Poppins", 12, "bold")).pack(pady=15)

        menu = [
            ("🏠 Dashboard", self.show_dashboard),
            ("📊 Analytics", self.show_analytics),
            ("🧠 AI Assistant", self.show_assistant),
            ("⚙ Settings", self.show_settings),
            ("🚪 Logout", self.show_login)
        ]

        for txt, cmd in menu:
            tk.Button(self.sidebar, text=txt, bg="#0f0f0f", fg="white", font=("Poppins", 11, "bold"),
                      activebackground="#00ADB5", bd=0, pady=12, command=cmd).pack(fill="x", pady=3)

        self.show_dashboard()

    def show_dashboard(self):
        self.clear_content()
        frame = tk.Frame(self.content_frame, bg="black")
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text="🛒 Dashboard", fg="#00ADB5", bg="black",
                 font=("Poppins", 20, "bold")).pack(pady=10)

        search_frame = tk.Frame(frame, bg="black")
        search_frame.pack(pady=5)
        tk.Label(search_frame, text="Search:", fg="white", bg="black").pack(side="left", padx=5)
        search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=search_var, width=40)
        search_entry.pack(side="left", padx=5)
        search_var.trace("w", lambda *args: self.update_table(search_var.get()))

        entry_frame = tk.Frame(frame, bg="black")
        entry_frame.pack(pady=10)
        tk.Label(entry_frame, text="Product URL:", bg="black", fg="white").grid(row=0, column=0, padx=5)
        url_entry = ttk.Entry(entry_frame, width=60)
        url_entry.grid(row=0, column=1, padx=5)
        tk.Label(entry_frame, text="Target ₹:", bg="black", fg="white").grid(row=0, column=2, padx=5)
        target_entry = ttk.Entry(entry_frame, width=10)
        target_entry.grid(row=0, column=3, padx=5)

        ttk.Button(entry_frame, text="Add", command=lambda: self.add_product(url_entry, target_entry)).grid(row=0, column=4, padx=10)
        ttk.Button(entry_frame, text="Manual Check", command=self.manual_check).grid(row=0, column=5, padx=10)
        ttk.Button(entry_frame, text="Export CSV", command=self.export_csv).grid(row=0, column=6, padx=10)

        self.table = ttk.Treeview(frame, columns=("Name", "Price", "Target", "Trend"), show="headings")
        for col in self.table["columns"]:
            self.table.heading(col, text=col)
            self.table.column(col, anchor="center", width=220)
        self.table.pack(pady=10, fill="both", expand=True)

        btn_frame = tk.Frame(frame, bg="black")
        btn_frame.pack(pady=5)
        ttk.Button(btn_frame, text="Delete Selected", command=self.delete_selected).pack(side="left", padx=10)
        ttk.Button(btn_frame, text="View History", command=self.show_history_graph).pack(side="left", padx=10)

        self.update_table()

    def show_analytics(self):
        self.clear_content()
        frame = tk.Frame(self.content_frame, bg="black")
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text="📈 Analytics", fg="#00ADB5", bg="black",
                 font=("Poppins", 20, "bold")).pack(pady=10)

        if not self.products:
            tk.Label(frame, text="No products tracked yet.", bg="black", fg="white", font=("Poppins", 11)).pack(padx=25)
            return

        for p in self.products:
            hist = p.get('history', []) if isinstance(p.get('history', []), list) else []
            if not hist:
                tk.Label(frame, text=f"{p.get('name','Unknown')[:60]}... (no history)", bg="black", fg="white", font=("Poppins", 11)).pack(anchor="w", padx=25)
                continue
            numeric_hist = [h for h in hist if isinstance(h, (int, float))]
            if not numeric_hist:
                tk.Label(frame, text=f"{p.get('name','Unknown')[:60]}... (no numeric history)", bg="black", fg="white", font=("Poppins", 11)).pack(anchor="w", padx=25)
                continue
            avg = sum(numeric_hist) / len(numeric_hist)
            trend = "📉 Drop" if numeric_hist[-1] < avg else "📈 Rise"
            tk.Label(frame, text=f"{p.get('name','Unknown')[:60]}...", bg="black", fg="white", font=("Poppins", 11)).pack(anchor="w", padx=25)
            tk.Label(frame, text=f"Avg ₹{avg:.2f} | High ₹{max(numeric_hist)} | Low ₹{min(numeric_hist)} | {trend}",
                     fg="#00ADB5", bg="black").pack(anchor="w", padx=40)
        ttk.Button(frame, text="Show Graphs", command=self.show_graphs).pack(pady=15)

    def show_assistant(self):
        self.clear_content()
        frame = tk.Frame(self.content_frame, bg="black")
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text="🧠 AI Assistant", fg="#00ADB5", bg="black",
                 font=("Poppins", 20, "bold")).pack(pady=10)

        chat_box = tk.Text(frame, bg="#121212", fg="white", height=20, wrap="word", font=("Poppins", 10))
        chat_box.pack(padx=10, pady=10, fill="both", expand=True)
        chat_box.insert("end", "AI Assistant: Hello! Ask me about prices, trends, or help.\n\n")

        user_input = ttk.Entry(frame, width=80)
        user_input.pack(pady=5)

        def send_query():
            query = user_input.get().strip()
            if not query:
                return
            chat_box.insert("end", f"You: {query}\n")
            response = self.fake_ai_response(query)
            chat_box.insert("end", f"AI: {response}\n\n")
            chat_box.see("end")
            user_input.delete(0, "end")

        ttk.Button(frame, text="Send", command=send_query).pack()

    def fake_ai_response(self, query):
        q = query.lower()
        if "trend" in q:
            return "Based on recent checks, prices are fluctuating slightly — monitor for drops."
        elif "help" in q:
            return "You can add URLs, set targets, and get alerts when prices fall. Try 'show analytics' or 'check prices'."
        elif "show analytics" in q:
            total = len(self.products)
            with_price = sum(1 for p in self.products if p.get('history'))
            return f"I see {total} products tracked, {with_price} with history. Open Analytics for details."
        else:
            return "I'll analyze your request and provide insights soon!"

    def show_settings(self):
        self.clear_content()
        frame = tk.Frame(self.content_frame, bg="black")
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text="⚙ Settings", fg="#00ADB5", bg="black",
                 font=("Poppins", 20, "bold")).pack(pady=20)

        ttk.Button(frame, text="Save Data", command=self.save_data).pack(pady=5)
        ttk.Button(frame, text="Load Data", command=self.load_data).pack(pady=5)
        ttk.Checkbutton(frame, text="Enable Notifications", variable=tk.BooleanVar(value=self.notifications_enabled),
                        command=lambda: self.toggle_setting("notif")).pack(pady=5)
        ttk.Checkbutton(frame, text="Enable Sound", variable=tk.BooleanVar(value=self.sound_enabled),
                        command=lambda: self.toggle_setting("sound")).pack(pady=5)
        ttk.Button(frame, text="Toggle Dark/Light Mode", command=self.toggle_theme).pack(pady=10)

    def toggle_setting(self, key):
        if key == "notif":
            self.notifications_enabled = not self.notifications_enabled
        elif key == "sound":
            self.sound_enabled = not self.sound_enabled

    def toggle_theme(self):
        self.theme = "light" if self.theme == "dark" else "dark"
        self.apply_theme()
        self.show_dashboard()

    def clear_all(self):
        for widget in self.winfo_children():
            widget.destroy()

    def clear_content(self):
        if self.content_frame:
            for widget in self.content_frame.winfo_children():
                widget.destroy()

    def add_product(self, url_entry, target_entry):
        url = url_entry.get().strip()
        target = target_entry.get().strip()
        if not url or not target:
            messagebox.showwarning("Warning", "Enter URL and target price.")
            return

        if "amazon" in url:
            name, price = get_amazon_price(url)
        elif "flipkart" in url:
            name, price = get_flipkart_price(url)
        else:
            messagebox.showerror("Error", "Only Amazon and Flipkart supported.")
            return
        if not name:
            messagebox.showerror("Error", "Unable to fetch product details.")
            return

        try:
            tval = float(target)
        except:
            messagebox.showerror("Error", "Target price must be numeric.")
            return

        product = {"url": url, "name": name, "target": tval, "price": price if price is not None else "N/A", "history": []}
        if price is not None:
            product["history"].append(price)
        self.products.append(product)
        self.update_table()
        self.save_data()

    def update_table(self, search=""):
        table = getattr(self, "table", None)
        if table is None:
            return
        for i in table.get_children():
            table.delete(i)
        for p in self.products:
            name = p.get("name", "Unknown")
            if search and search.lower() not in name.lower():
                continue
            price = p.get("price", "N/A")
            target = p.get("target", "N/A")
            trend = self.predict_trend(p.get("history", []))
            price_display = f"₹{price}" if isinstance(price, (int, float)) else price
            target_display = f"₹{target}" if isinstance(target, (int, float)) else target
            table.insert("", "end", values=(name[:40], price_display, target_display, trend))

    def predict_trend(self, history):
        try:
            if len(history) < 2:
                return "🔸 Stable"
            diff = history[-1] - history[-2]
            return "📈 Rising" if diff > 0 else "📉 Dropping"
        except Exception:
            return "🔸 Stable"

    def delete_selected(self):
        table = getattr(self, "table", None)
        if table is None:
            return
        selected = table.selection()
        if not selected:
            return
        index = table.index(selected[0])
        if 0 <= index < len(self.products):
            del self.products[index]
        self.update_table()
        self.save_data()

    def show_history_graph(self):
        table = getattr(self, "table", None)
        if table is None:
            return
        selected = table.selection()
        if not selected:
            return
        index = table.index(selected[0])
        if index < 0 or index >= len(self.products):
            return
        p = self.products[index]
        hist = p.get("history", [])
        if not hist:
            messagebox.showinfo("No history", "No history available for this product.")
            return
        if all(isinstance(h, dict) and "price" in h for h in hist):
            prices = [h["price"] for h in hist]
        else:
            prices = [h for h in hist if isinstance(h, (int, float))]
        if not prices:
            messagebox.showinfo("No numeric history", "No numeric price entries to plot.")
            return
        plt.figure()
        plt.title(p.get("name", "")[:50])
        plt.plot(prices, marker="o")
        plt.xlabel("Checks")
        plt.ylabel("Price ₹")
        plt.grid(True)
        plt.show()

    def manual_check(self):
        for p in self.products:
            try:
                if "amazon" in p.get('url', ''):
                    _, new_price = get_amazon_price(p['url'])
                else:
                    _, new_price = get_flipkart_price(p['url'])
                if new_price:
                    if "history" not in p or not isinstance(p["history"], list):
                        p["history"] = []
                    p['history'].append(new_price)
                    p['price'] = new_price
                    if new_price <= p.get('target', float('inf')) and self.notifications_enabled:
                        if self.sound_enabled:
                            play_sound()
                        try:
                            notification.notify(
                                title="Price Drop Alert!",
                                message=f"{p['name'][:40]} now ₹{new_price}",
                                timeout=5
                            )
                        except Exception:
                            pass
            except Exception:
                continue
        self.update_table()
        self.save_data()

    def show_graphs(self):
        for p in self.products:
            hist = p.get("history", [])
            if all(isinstance(h, dict) and "price" in h for h in hist):
                prices = [h["price"] for h in hist]
            else:
                prices = [h for h in hist if isinstance(h, (int, float))]
            if not prices:
                continue
            plt.figure()
            plt.title(p.get('name','')[:40])
            plt.plot(prices, marker='o')
            plt.xlabel("Check #")
            plt.ylabel("Price ₹")
            plt.grid(True)
            plt.show()

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Product", "Current Price", "Target", "History"])
            for p in self.products:
                writer.writerow([p.get('name'), p.get('price'), p.get('target'), p.get('history')])
        messagebox.showinfo("Exported", "Data exported successfully!")

    def save_data(self):
        try:
            with open("products.json", "w", encoding="utf-8") as f:
                json.dump(self.products, f, indent=2)
        except Exception as e:
            messagebox.showerror("Save Error", f"Could not save data: {e}")

    def load_data(self):
        try:
            with open("products.json", "r", encoding="utf-8") as f:
                self.products = json.load(f)
        except Exception:
            self.products = []

if __name__ == "__main__":
    app = PriceTrackerApp()
    app.mainloop()
