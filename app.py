import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from datetime import datetime
import csv
from reportlab.pdfgen import canvas

# Couleurs du thème café
COLOR_BACKGROUND = "#F5F5DC"  # Beige clair
COLOR_PRIMARY = "#6F4E37"     # Marron café
COLOR_SECONDARY = "#C4A484"   # Marron clair
COLOR_ACCENT = "#3E2723"      # Marron foncé
COLOR_TEXT = "#FFFFFF"        # Blanc pour texte sur fond foncé
COLOR_TEXT_LIGHT = "#000000"  # Noir pour texte sur fond clair

class Database:
    def __init__(self):
        self.conn = sqlite3.connect('cafe_orders.db')
        self.create_tables()

    def create_tables(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                table_number TEXT,
                phone TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price REAL NOT NULL
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER,
                date TEXT NOT NULL,
                status TEXT NOT NULL,
                total REAL NOT NULL,
                FOREIGN KEY (client_id) REFERENCES clients (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER,
                item_id INTEGER,
                quantity INTEGER NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders (id),
                FOREIGN KEY (item_id) REFERENCES items (id)
            )
        ''')
        self.conn.commit()
        
        # Insertion d'exemples si la base est vide
        if not cursor.execute("SELECT 1 FROM items LIMIT 1").fetchone():
            self.insert_sample_data()

    def insert_sample_data(self):
        cursor = self.conn.cursor()
        # Items de café typiques
        sample_items = [
            ("Expresso", 2.5),
            ("Double Expresso", 3.0),
            ("Café au lait", 3.0),
            ("Cappuccino", 3.5),
            ("Latte Macchiato", 4.0),
            ("Chocolat Chaud Viennois", 4.5),
            ("Thé", 2.0),
            ("Eau minérale", 1.5),
            ("Soda", 2.0),
            ("Jus d'orange", 2.5),
            ("smoothie", 4.5),
            ("milkshake", 4.0),
            ("Croissant", 1.8),
            ("pain", 2.0),
            ("Macaron", 1.5),
            ("Muffin", 2.0),
            ("Brownie", 2.5),
            ("Tarte aux pommes", 3.0),
            ("Morceau gateau", 4.0),
            ("pancakes", 5.0),
            ("waffles", 6.0),
            ("crepes", 5.0),
            ("Sandwich", 5.0),
            ("pasta", 6.0),
            ("tacos", 5.0),
            ("burger", 7.0),
            ("pizza", 8.0),
            ("salmon", 10.0),
            ("steak", 12.0),
            ("sushi", 15.0),
            ("Salade", 6.5),
            ("salade de fruit", 4.0),
            ("ice cream", 3.0),
            ("flan", 2.5)


        ]
        cursor.executemany("INSERT INTO items (name, price) VALUES (?, ?)", sample_items)
        self.conn.commit()

    def get_items(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, name, price FROM items")
        return cursor.fetchall()

    def add_order(self, client_name, table_number, phone, items, status="En cours"):
        cursor = self.conn.cursor()
        
        # Ajouter le client
        cursor.execute(
            "INSERT INTO clients (name, table_number, phone) VALUES (?, ?, ?)",
            (client_name, table_number, phone)
        )
        client_id = cursor.lastrowid
        
        # Calculer le total
        total = sum(quantity * price for _, quantity, price in items)
        
        # Ajouter la commande
        cursor.execute(
            "INSERT INTO orders (client_id, date, status, total) VALUES (?, ?, ?, ?)",
            (client_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), status, total)
        )
        order_id = cursor.lastrowid
        
        # Ajouter les articles de la commande
        for item_id, quantity, _ in items:
            cursor.execute(
                "INSERT INTO order_items (order_id, item_id, quantity) VALUES (?, ?, ?)",
                (order_id, item_id, quantity)
            )
        
        self.conn.commit()
        return order_id

    def get_orders(self, date_filter=None, status_filter=None, client_filter=None):
        cursor = self.conn.cursor()
        query = '''
            SELECT o.id, c.name, c.table_number, o.date, o.status, o.total
            FROM orders o
            JOIN clients c ON o.client_id = c.id
            WHERE 1=1
        '''
        params = []
        
        if date_filter:
            query += " AND date LIKE ?"
            params.append(f"{date_filter}%")
        
        if status_filter:
            query += " AND status = ?"
            params.append(status_filter)
        
        if client_filter:
            query += " AND c.name LIKE ?"
            params.append(f"%{client_filter}%")
        
        query += " ORDER BY o.date DESC"
        cursor.execute(query, params)
        return cursor.fetchall()

    def get_order_details(self, order_id):
        cursor = self.conn.cursor()
        # Détails de base de la commande
        cursor.execute('''
            SELECT o.id, c.name, c.table_number, c.phone, o.date, o.status, o.total
            FROM orders o
            JOIN clients c ON o.client_id = c.id
            WHERE o.id = ?
        ''', (order_id,))
        order_info = cursor.fetchone()
        
        if not order_info:
            return None, []
        
        # Articles de la commande
        cursor.execute('''
            SELECT i.name, oi.quantity, i.price
            FROM order_items oi
            JOIN items i ON oi.item_id = i.id
            WHERE oi.order_id = ?
        ''', (order_id,))
        items = cursor.fetchall()
        
        return order_info, items

    def update_order_status(self, order_id, new_status):
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (new_status, order_id)
        )
        self.conn.commit()

    def delete_order(self, order_id):
        cursor = self.conn.cursor()
        # Récupérer l'ID du client pour le supprimer aussi
        cursor.execute("SELECT client_id FROM orders WHERE id = ?", (order_id,))
        client_id = cursor.fetchone()[0]
        
        # Supprimer les articles de la commande
        cursor.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
        # Supprimer la commande
        cursor.execute("DELETE FROM orders WHERE id = ?", (order_id,))
        # Supprimer le client
        cursor.execute("DELETE FROM clients WHERE id = ?", (client_id,))
        
        self.conn.commit()

    def get_stats(self, date_from=None, date_to=None):
        cursor = self.conn.cursor()
        
        # Chiffre d'affaires
        query = "SELECT SUM(total) FROM orders WHERE 1=1"
        params = []
        
        if date_from and date_to:
            query += " AND date BETWEEN ? AND ?"
            params.extend([date_from, date_to])
        elif date_from:
            query += " AND date >= ?"
            params.append(date_from)
        elif date_to:
            query += " AND date <= ?"
            params.append(date_to)
        
        cursor.execute(query, params)
        total_revenue = cursor.fetchone()[0] or 0
        
        # Articles les plus vendus
        query = '''
            SELECT i.name, SUM(oi.quantity) as total_quantity
            FROM order_items oi
            JOIN items i ON oi.item_id = i.id
            JOIN orders o ON oi.order_id = o.id
            WHERE 1=1
        '''
        params = []
        
        if date_from and date_to:
            query += " AND o.date BETWEEN ? AND ?"
            params.extend([date_from, date_to])
        elif date_from:
            query += " AND o.date >= ?"
            params.append(date_from)
        elif date_to:
            query += " AND o.date <= ?"
            params.append(date_to)
        
        query += " GROUP BY i.name ORDER BY total_quantity DESC LIMIT 5"
        cursor.execute(query, params)
        top_items = cursor.fetchall()
        
        return total_revenue, top_items

class OrderForm(tk.Toplevel):
    def __init__(self, parent, db, order_id=None):
        super().__init__(parent)
        self.db = db
        self.order_id = order_id
        self.items_selected = []
        
        # Configuration de la fenêtre
        self.title("Nouvelle Commande" if not order_id else "Modifier Commande")
        self.geometry("600x500")
        self.configure(bg=COLOR_BACKGROUND)
        
        # Style
        self.style = ttk.Style()
        self.style.configure("TFrame", background=COLOR_BACKGROUND)
        self.style.configure("TLabel", background=COLOR_BACKGROUND, foreground=COLOR_ACCENT)
        self.style.configure("TButton", background=COLOR_SECONDARY, foreground=COLOR_TEXT_LIGHT)
        self.style.map("TButton", background=[("active", COLOR_PRIMARY)])
        
        # Cadre principal
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Informations client
        client_frame = ttk.LabelFrame(main_frame, text="Informations Client", padding="10")
        client_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(client_frame, text="Nom:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.client_name = ttk.Entry(client_frame)
        self.client_name.grid(row=0, column=1, sticky=tk.EW, padx=5, pady=5)
        
        ttk.Label(client_frame, text="Numéro de Table:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        self.table_number = ttk.Entry(client_frame)
        self.table_number.grid(row=1, column=1, sticky=tk.EW, padx=5, pady=5)
        
        ttk.Label(client_frame, text="Téléphone:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        self.phone = ttk.Entry(client_frame)
        self.phone.grid(row=2, column=1, sticky=tk.EW, padx=5, pady=5)
        
        # Articles
        items_frame = ttk.LabelFrame(main_frame, text="Articles", padding="10")
        items_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Liste des articles disponibles
        items_available_frame = ttk.Frame(items_frame)
        items_available_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        ttk.Label(items_available_frame, text="Articles disponibles:").pack(anchor=tk.W)
        self.items_listbox = tk.Listbox(items_available_frame, height=10, selectmode=tk.SINGLE)
        self.items_listbox.pack(fill=tk.BOTH, expand=True)
        
        # Remplir la liste des articles
        self.all_items = self.db.get_items()
        for item_id, name, price in self.all_items:
            self.items_listbox.insert(tk.END, f"{name} - {price:.2f}€")
        
        # Contrôles pour ajouter un article
        add_item_frame = ttk.Frame(items_available_frame)
        add_item_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(add_item_frame, text="Quantité:").pack(side=tk.LEFT, padx=5)
        self.quantity = ttk.Spinbox(add_item_frame, from_=1, to=10, width=5)
        self.quantity.pack(side=tk.LEFT, padx=5)
        
        add_button = ttk.Button(add_item_frame, text="Ajouter", command=self.add_item)
        add_button.pack(side=tk.LEFT, padx=5)
        
        # Articles sélectionnés
        items_selected_frame = ttk.Frame(items_frame)
        items_selected_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)
        
        ttk.Label(items_selected_frame, text="Articles commandés:").pack(anchor=tk.W)
        self.selected_items_tree = ttk.Treeview(items_selected_frame, columns=("quantity", "price", "total"), show="headings")
        self.selected_items_tree.heading("quantity", text="Quantité")
        self.selected_items_tree.heading("price", text="Prix unitaire")
        self.selected_items_tree.heading("total", text="Total")
        self.selected_items_tree.column("quantity", width=80, anchor=tk.CENTER)
        self.selected_items_tree.column("price", width=100, anchor=tk.CENTER)
        self.selected_items_tree.column("total", width=100, anchor=tk.CENTER)
        self.selected_items_tree.pack(fill=tk.BOTH, expand=True)
        
        remove_button = ttk.Button(items_selected_frame, text="Supprimer", command=self.remove_item)
        remove_button.pack(pady=5)
        
        # Statut de la commande
        status_frame = ttk.Frame(main_frame)
        status_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(status_frame, text="Statut:").pack(side=tk.LEFT, padx=5)
        self.status = ttk.Combobox(status_frame, values=["En cours", "Livrée", "Annulée"], state="readonly")
        self.status.pack(side=tk.LEFT, padx=5)
        self.status.set("En cours")
        
        # Boutons
        buttons_frame = ttk.Frame(main_frame)
        buttons_frame.pack(fill=tk.X, pady=10)
        
        save_button = ttk.Button(buttons_frame, text="Enregistrer", command=self.save_order)
        save_button.pack(side=tk.RIGHT, padx=5)
        
        cancel_button = ttk.Button(buttons_frame, text="Annuler", command=self.destroy)
        cancel_button.pack(side=tk.RIGHT, padx=5)
        
        # Si modification, charger les données existantes
        if order_id:
            self.load_order_data()
    
    def load_order_data(self):
        order_info, items = self.db.get_order_details(self.order_id)
        if not order_info:
            return
        
        _, client_name, table_number, phone, _, status, _ = order_info
        self.client_name.insert(0, client_name)
        self.table_number.insert(0, table_number)
        self.phone.insert(0, phone)
        self.status.set(status)
        
        for name, quantity, price in items:
            # Trouver l'ID de l'article
            item_id = None
            for id, n, p in self.all_items:
                if n == name and p == price:
                    item_id = id
                    break
            
            if item_id is not None:
                self.items_selected.append((item_id, quantity, price))
                self.selected_items_tree.insert("", tk.END, values=(quantity, f"{price:.2f}€", f"{quantity * price:.2f}€"))
    
    def add_item(self):
        selection = self.items_listbox.curselection()
        if not selection:
            messagebox.showwarning("Attention", "Veuillez sélectionner un article")
            return
        
        try:
            quantity = int(self.quantity.get())
            if quantity <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Attention", "Veuillez entrer une quantité valide")
            return
        
        selected_index = selection[0]
        item_id, name, price = self.all_items[selected_index]
        
        # Vérifier si l'article est déjà sélectionné
        for i, (existing_id, _, _) in enumerate(self.items_selected):
            if existing_id == item_id:
                # Mettre à jour la quantité
                old_quantity = self.items_selected[i][1]
                self.items_selected[i] = (item_id, old_quantity + quantity, price)
                
                # Mettre à jour l'affichage
                for child in self.selected_items_tree.get_children():
                    values = self.selected_items_tree.item(child)['values']
                    if values[1] == f"{price:.2f}€":
                        self.selected_items_tree.item(child, values=(
                            old_quantity + quantity,
                            f"{price:.2f}€",
                            f"{(old_quantity + quantity) * price:.2f}€"
                        ))
                        return
                return
        
        # Ajouter le nouvel article
        self.items_selected.append((item_id, quantity, price))
        self.selected_items_tree.insert("", tk.END, values=(
            quantity,
            f"{price:.2f}€",
            f"{quantity * price:.2f}€"
        ))
    
    def remove_item(self):
        selection = self.selected_items_tree.selection()
        if not selection:
            messagebox.showwarning("Attention", "Veuillez sélectionner un article à supprimer")
            return
        
        selected_item = selection[0]
        values = self.selected_items_tree.item(selected_item)['values']
        price = float(values[1].replace("€", "").strip())
        quantity = int(values[0])
        
        # Trouver et supprimer l'article de la liste
        for i, (item_id, q, p) in enumerate(self.items_selected):
            if p == price and q == quantity:
                del self.items_selected[i]
                break
        
        self.selected_items_tree.delete(selected_item)
    
    def save_order(self):
        client_name = self.client_name.get().strip()
        if not client_name:
            messagebox.showwarning("Attention", "Le nom du client est obligatoire")
            return
        
        if not self.items_selected:
            messagebox.showwarning("Attention", "Veuillez ajouter au moins un article")
            return
        
        table_number = self.table_number.get().strip()
        phone = self.phone.get().strip()
        status = self.status.get()
        
        try:
            if self.order_id:
                # Pour la simplicité, on supprime et recrée la commande
                self.db.delete_order(self.order_id)
            
            order_id = self.db.add_order(client_name, table_number, phone, self.items_selected, status)
            messagebox.showinfo("Succès", f"Commande {'enregistrée' if not self.order_id else 'mise à jour'} avec succès (ID: {order_id})")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Erreur", f"Une erreur est survenue: {str(e)}")

class StatsWindow(tk.Toplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        
        # Configuration de la fenêtre
        self.title("Statistiques")
        self.geometry("600x400")
        self.configure(bg=COLOR_BACKGROUND)
        
        # Style
        self.style = ttk.Style()
        self.style.configure("TFrame", background=COLOR_BACKGROUND)
        self.style.configure("TLabel", background=COLOR_BACKGROUND, foreground=COLOR_ACCENT)
        self.style.configure("TButton", background=COLOR_SECONDARY, foreground=COLOR_TEXT_LIGHT)
        self.style.map("TButton", background=[("active", COLOR_PRIMARY)])
        
        # Cadre principal
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Filtres
        filters_frame = ttk.LabelFrame(main_frame, text="Filtres", padding="10")
        filters_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(filters_frame, text="Du:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        self.date_from = ttk.Entry(filters_frame)
        self.date_from.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(filters_frame, text="Au:").grid(row=0, column=2, padx=5, pady=5, sticky=tk.W)
        self.date_to = ttk.Entry(filters_frame)
        self.date_to.grid(row=0, column=3, padx=5, pady=5)
        
        update_button = ttk.Button(filters_frame, text="Mettre à jour", command=self.update_stats)
        update_button.grid(row=0, column=4, padx=5, pady=5)
        
        # Statistiques
        stats_frame = ttk.Frame(main_frame)
        stats_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Chiffre d'affaires
        revenue_frame = ttk.LabelFrame(stats_frame, text="Chiffre d'affaires", padding="10")
        revenue_frame.pack(fill=tk.X, pady=5)
        
        self.revenue_label = ttk.Label(revenue_frame, text="0.00 €", font=("Arial", 14, "bold"))
        self.revenue_label.pack()
        
        # Articles populaires
        items_frame = ttk.LabelFrame(stats_frame, text="Articles les plus populaires", padding="10")
        items_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        columns = ("name", "quantity")
        self.top_items_tree = ttk.Treeview(items_frame, columns=columns, show="headings")
        self.top_items_tree.heading("name", text="Article")
        self.top_items_tree.heading("quantity", text="Quantité vendue")
        self.top_items_tree.column("name", width=300)
        self.top_items_tree.column("quantity", width=150, anchor=tk.CENTER)
        self.top_items_tree.pack(fill=tk.BOTH, expand=True)
        
        # Boutons d'export
        export_frame = ttk.Frame(main_frame)
        export_frame.pack(fill=tk.X, pady=5)
        
        csv_button = ttk.Button(export_frame, text="Exporter en CSV", command=self.export_csv)
        csv_button.pack(side=tk.LEFT, padx=5)
        
        pdf_button = ttk.Button(export_frame, text="Exporter en PDF", command=self.export_pdf)
        pdf_button.pack(side=tk.LEFT, padx=5)
        
        # Charger les stats initiales
        self.update_stats()
    
    def update_stats(self):
        date_from = self.date_from.get().strip() or None
        date_to = self.date_to.get().strip() or None
        
        total_revenue, top_items = self.db.get_stats(date_from, date_to)
        
        # Mettre à jour le chiffre d'affaires
        self.revenue_label.config(text=f"{total_revenue:.2f} €")
        
        # Mettre à jour les articles populaires
        for item in self.top_items_tree.get_children():
            self.top_items_tree.delete(item)
        
        for name, quantity in top_items:
            self.top_items_tree.insert("", tk.END, values=(name, quantity))
    
    def export_csv(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Fichiers CSV", "*.csv")],
            title="Enregistrer les statistiques"
        )
        
        if not file_path:
            return
        
        date_from = self.date_from.get().strip() or "Toutes dates"
        date_to = self.date_to.get().strip() or "Toutes dates"
        
        total_revenue, top_items = self.db.get_stats(
            self.date_from.get().strip() or None,
            self.date_to.get().strip() or None
        )
        
        try:
            with open(file_path, mode='w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file, delimiter=';')
                
                # En-tête
                writer.writerow(["Statistiques du Café"])
                writer.writerow([f"Période: Du {date_from} au {date_to}"])
                writer.writerow([])
                
                # Chiffre d'affaires
                writer.writerow(["Chiffre d'affaires total", f"{total_revenue:.2f} €"])
                writer.writerow([])
                
                # Articles populaires
                writer.writerow(["Articles les plus populaires", "Quantité vendue"])
                for name, quantity in top_items:
                    writer.writerow([name, quantity])
                
            messagebox.showinfo("Succès", f"Les statistiques ont été exportées avec succès dans {file_path}")
        except Exception as e:
            messagebox.showerror("Erreur", f"Une erreur est survenue lors de l'export: {str(e)}")
    
    def export_pdf(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("Fichiers PDF", "*.pdf")],
            title="Enregistrer les statistiques"
        )
        
        if not file_path:
            return
        
        date_from = self.date_from.get().strip() or "Toutes dates"
        date_to = self.date_to.get().strip() or "Toutes dates"
        
        total_revenue, top_items = self.db.get_stats(
            self.date_from.get().strip() or None,
            self.date_to.get().strip() or None
        )
        
        try:
            c = canvas.Canvas(file_path)
            width, height = 600, 800
            
            # Titre
            c.setFont("Helvetica-Bold", 16)
            c.drawString(50, height - 50, "Statistiques du Café")
            
            # Période
            c.setFont("Helvetica", 12)
            c.drawString(50, height - 80, f"Période: Du {date_from} au {date_to}")
            
            # Chiffre d'affaires
            c.setFont("Helvetica-Bold", 14)
            c.drawString(50, height - 120, "Chiffre d'affaires total:")
            c.setFont("Helvetica", 12)
            c.drawString(50, height - 140, f"{total_revenue:.2f} €")
            
            # Articles populaires
            c.setFont("Helvetica-Bold", 14)
            c.drawString(50, height - 180, "Articles les plus populaires:")
            
            c.setFont("Helvetica", 12)
            y_pos = height - 200
            for name, quantity in top_items:
                c.drawString(70, y_pos, f"- {name}: {quantity} vendus")
                y_pos -= 20
            
            c.save()
            messagebox.showinfo("Succès", f"Les statistiques ont été exportées avec succès dans {file_path}")
        except Exception as e:
            messagebox.showerror("Erreur", f"Une erreur est survenue lors de l'export: {str(e)}")

class CafeOrderApp:
    def __init__(self, root):
        self.root = root
        self.db = Database()
        
        # Configuration de la fenêtre principale
        self.root.title("Gestion des Commandes - Café")
        self.root.geometry("1000x600")
        self.root.configure(bg=COLOR_BACKGROUND)
        
        # Style
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        
        # Configurer les styles avec nos couleurs café
        self.style.configure("TFrame", background=COLOR_BACKGROUND)
        self.style.configure("TLabel", background=COLOR_BACKGROUND, foreground=COLOR_ACCENT)
        self.style.configure("TButton", background=COLOR_SECONDARY, foreground=COLOR_TEXT_LIGHT)
        self.style.map("TButton", background=[("active", COLOR_PRIMARY)])
        self.style.configure("Treeview", background="white", fieldbackground="white", foreground=COLOR_TEXT_LIGHT)
        self.style.configure("Treeview.Heading", background=COLOR_PRIMARY, foreground=COLOR_TEXT, font=('Arial', 10, 'bold'))
        self.style.map("Treeview", background=[("selected", COLOR_SECONDARY)])
        
        # Barre de menu
        self.create_menu()
        
        # Barre d'outils
        self.create_toolbar()
        
        # Tableau des commandes
        self.create_orders_table()
        
        # Barre de statut
        self.create_statusbar()
        
        # Charger les commandes initiales
        self.refresh_orders()
    
    def create_menu(self):
        menubar = tk.Menu(self.root)
        
        # Menu Fichier
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Nouvelle Commande", command=self.new_order, accelerator="Ctrl+N")
        file_menu.add_separator()
        file_menu.add_command(label="Quitter", command=self.root.quit)
        menubar.add_cascade(label="Fichier", menu=file_menu)
        
        # Menu Affichage
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="Statistiques", command=self.show_stats)
        menubar.add_cascade(label="Affichage", menu=view_menu)
        
        # Menu Aide
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="À propos", command=self.show_about)
        menubar.add_cascade(label="Aide", menu=help_menu)
        
        self.root.config(menu=menubar)
        
        # Raccourcis clavier
        self.root.bind("<Control-n>", lambda e: self.new_order())
    
    def create_toolbar(self):
        toolbar = ttk.Frame(self.root, padding="5")
        toolbar.pack(side=tk.TOP, fill=tk.X)
        
        new_button = ttk.Button(toolbar, text="Nouvelle Commande", command=self.new_order)
        new_button.pack(side=tk.LEFT, padx=5)
        
        edit_button = ttk.Button(toolbar, text="Modifier", command=self.edit_order)
        edit_button.pack(side=tk.LEFT, padx=5)
        
        delete_button = ttk.Button(toolbar, text="Supprimer", command=self.delete_order)
        delete_button.pack(side=tk.LEFT, padx=5)
        
        refresh_button = ttk.Button(toolbar, text="Actualiser", command=self.refresh_orders)
        refresh_button.pack(side=tk.LEFT, padx=5)
        
        # Filtres
        filter_frame = ttk.Frame(toolbar)
        filter_frame.pack(side=tk.LEFT, padx=10)
        
        ttk.Label(filter_frame, text="Filtrer par:").pack(side=tk.LEFT)
        
        self.filter_date = ttk.Entry(filter_frame, width=10)
        self.filter_date.pack(side=tk.LEFT, padx=5)
        self.filter_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        
        self.filter_status = ttk.Combobox(filter_frame, values=["Tous", "En cours", "Livrée", "Annulée"], width=8, state="readonly")
        self.filter_status.pack(side=tk.LEFT, padx=5)
        self.filter_status.set("Tous")
        
        self.filter_client = ttk.Entry(filter_frame, width=15)
        self.filter_client.pack(side=tk.LEFT, padx=5)
        self.filter_client.insert(0, "")
        
        filter_button = ttk.Button(filter_frame, text="Appliquer", command=self.apply_filters)
        filter_button.pack(side=tk.LEFT, padx=5)
    
    def create_orders_table(self):
        table_frame = ttk.Frame(self.root)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Treeview pour afficher les commandes
        columns = ("id", "client", "table", "date", "total", "status")
        self.orders_tree = ttk.Treeview(
            table_frame, 
            columns=columns, 
            show="headings",
            selectmode="browse"
        )
        
        # Configurer les colonnes
        self.orders_tree.heading("id", text="ID")
        self.orders_tree.heading("client", text="Client")
        self.orders_tree.heading("table", text="Table")
        self.orders_tree.heading("date", text="Date")
        self.orders_tree.heading("total", text="Total")
        self.orders_tree.heading("status", text="Statut")
        
        self.orders_tree.column("id", width=50, anchor=tk.CENTER)
        self.orders_tree.column("client", width=150)
        self.orders_tree.column("table", width=80, anchor=tk.CENTER)
        self.orders_tree.column("date", width=150)
        self.orders_tree.column("total", width=100, anchor=tk.E)
        self.orders_tree.column("status", width=100, anchor=tk.CENTER)
        
        # Barre de défilement
        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.orders_tree.yview)
        self.orders_tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.orders_tree.pack(fill=tk.BOTH, expand=True)
        
        # Double-clic pour modifier
        self.orders_tree.bind("<Double-1>", lambda e: self.edit_order())
    
    def create_statusbar(self):
        self.statusbar = ttk.Label(
            self.root, 
            text="Prêt", 
            relief=tk.SUNKEN,
            anchor=tk.W,
            background=COLOR_SECONDARY,
            foreground=COLOR_TEXT_LIGHT
        )
        self.statusbar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def refresh_orders(self):
        # Effacer les données actuelles
        for item in self.orders_tree.get_children():
            self.orders_tree.delete(item)
        
        # Récupérer les filtres
        date_filter = self.filter_date.get().strip() or None
        status_filter = self.filter_status.get().strip() if self.filter_status.get() != "Tous" else None
        client_filter = self.filter_client.get().strip() or None
        
        # Charger les commandes depuis la base de données
        orders = self.db.get_orders(date_filter, status_filter, client_filter)
        
        # Ajouter les commandes au tableau
        for order in orders:
            order_id, client, table, date, status, total = order
            self.orders_tree.insert("", tk.END, values=(
                order_id,
                client,
                table,
                date,
                f"{total:.2f} €",
                status
            ))
        
        # Mettre à jour la barre de statut
        self.statusbar.config(text=f"{len(orders)} commandes affichées")
    
    def apply_filters(self):
        self.refresh_orders()
    
    def new_order(self):
        OrderForm(self.root, self.db)
        self.refresh_orders()
    
    def edit_order(self):
        selection = self.orders_tree.selection()
        if not selection:
            messagebox.showwarning("Attention", "Veuillez sélectionner une commande à modifier")
            return
        
        selected_item = selection[0]
        order_id = self.orders_tree.item(selected_item)['values'][0]
        
        OrderForm(self.root, self.db, order_id)
        self.refresh_orders()
    
    def delete_order(self):
        selection = self.orders_tree.selection()
        if not selection:
            messagebox.showwarning("Attention", "Veuillez sélectionner une commande à supprimer")
            return
        
        selected_item = selection[0]
        order_id = self.orders_tree.item(selected_item)['values'][0]
        
        if messagebox.askyesno("Confirmation", "Êtes-vous sûr de vouloir supprimer cette commande ?"):
            try:
                self.db.delete_order(order_id)
                self.refresh_orders()
                messagebox.showinfo("Succès", "Commande supprimée avec succès")
            except Exception as e:
                messagebox.showerror("Erreur", f"Une erreur est survenue: {str(e)}")
    
    def show_stats(self):
        StatsWindow(self.root, self.db)
    
    def show_about(self):
        messagebox.showinfo("À propos", 
            "Gestion des Commandes pour Café\n\n"
            "Version 1.0\n"
            "© 2025 - Café Management\n\n"
            "Une application pour gérer les commandes dans un café.")

def main():
    root = tk.Tk()
    app = CafeOrderApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()