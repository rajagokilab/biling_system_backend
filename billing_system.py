import tkinter as tk
from tkinter import ttk, messagebox
from fpdf import FPDF
import csv
from datetime import datetime
import os
import platform
import subprocess
from collections import defaultdict

# ------------------- Load Products from CSV -------------------
def load_products():
    products = {}
    try:
        with open("products.csv", "r") as file:
            reader = csv.DictReader(file)
            for row in reader:
                products[row["Item Name"]] = {"price": float(row["Price"]), "stock": int(row["Stock"])}
    except FileNotFoundError:
        messagebox.showerror("Error", "products.csv not found!")
    return products

products = load_products()
invoice_items = []

# ------------------- Functions -------------------
def update_price(event):
    selected = item_name.get()
    if selected in products:
        item_price.delete(0, tk.END)
        item_price.insert(0, str(products[selected]["price"]))

def insert_tree_row(item):
    index = len(tree.get_children())
    tag = 'evenrow' if index % 2 == 0 else 'oddrow'
    tree.insert("", "end", values=(item["name"], item["price"], item["qty"], item["total"]), tags=(tag,))

def add_item():
    try:
        name = item_name.get()
        if name not in products:
            messagebox.showerror("Error", "Select a valid item")
            return
        qty = int(item_quantity.get())
        if qty > products[name]["stock"]:
            messagebox.showerror("Error", f"Insufficient stock. Available: {products[name]['stock']}")
            return
        price = products[name]["price"]
        total = round(price * qty, 2)
        invoice_items.append({"name": name, "price": price, "qty": qty, "total": total})
        insert_tree_row({"name": name, "price": price, "qty": qty, "total": total})
        # Reset fields
        item_name.set("Select Item")
        item_price.delete(0, tk.END)
        item_quantity.delete(0, tk.END)
    except ValueError:
        messagebox.showerror("Error", "Enter valid quantity")

def save_invoice_csv(customer_name, items, total, gst, final_amount):
    with open("sales.csv", "a", newline="") as file:
        writer = csv.writer(file)
        for item in items:
            writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                             customer_name, item["name"], item["price"], item["qty"],
                             item["total"], gst, final_amount])

def update_stock_after_sale():
    for item in invoice_items:
        products[item["name"]]["stock"] -= item["qty"]
    with open("products.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Item Name", "Price", "Stock"])
        for name, data in products.items():
            writer.writerow([name, data["price"], data["stock"]])

def print_invoice(filename):
    system_name = platform.system()
    try:
        if system_name == "Windows":
            os.startfile(filename, "print")
        else:
            subprocess.run(["lp", filename])
        messagebox.showinfo("Print", f"Invoice sent to printer: {filename}")
    except Exception as e:
        messagebox.showerror("Print Error", f"Could not print invoice: {e}")

def generate_invoice():
    if not invoice_items:
        messagebox.showerror("Error", "Add items first!")
        return
    name = customer_name.get()
    if not name:
        messagebox.showerror("Error", "Enter customer name")
        return

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 20)
    pdf.cell(0, 10, "My Shop Name", ln=True, align="C")
    pdf.set_font("Arial", "", 12)
    pdf.cell(0, 8, "123, Shop Street, City, State", ln=True, align="C")
    pdf.cell(0, 8, "Phone: +91-1234567890 | GSTIN: 29ABCDE1234F2Z5", ln=True, align="C")
    pdf.ln(10)

    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "INVOICE", ln=True, align="C")
    pdf.ln(5)
    pdf.set_font("Arial", "", 12)
    pdf.cell(100, 8, f"Customer Name: {name}", ln=0)
    pdf.cell(0, 8, f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=1)
    pdf.ln(5)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(60, 10, "Item", 1, 0, "C")
    pdf.cell(40, 10, "Price", 1, 0, "C")
    pdf.cell(30, 10, "Qty", 1, 0, "C")
    pdf.cell(40, 10, "Total", 1, 1, "C")

    pdf.set_font("Arial", "", 12)
    total_amount = 0
    for item in invoice_items:
        pdf.cell(60, 10, item["name"], 1, 0, "C")
        pdf.cell(40, 10, f"{item['price']:.2f}", 1, 0, "C")
        pdf.cell(30, 10, str(item["qty"]), 1, 0, "C")
        pdf.cell(40, 10, f"{item['total']:.2f}", 1, 1, "C")
        total_amount += item["total"]

    gst = round(total_amount * 0.18, 2)
    final_amount = round(total_amount + gst, 2)

    pdf.ln(5)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(130, 10, "Subtotal:", 0, 0, "R")
    pdf.cell(40, 10, f"{total_amount:.2f}", 1, 1, "C")
    pdf.cell(130, 10, "GST (18%):", 0, 0, "R")
    pdf.cell(40, 10, f"{gst:.2f}", 1, 1, "C")
    pdf.cell(130, 10, "Total Amount:", 0, 0, "R")
    pdf.cell(40, 10, f"{final_amount:.2f}", 1, 1, "C")
    pdf.ln(10)
    pdf.set_font("Arial", "I", 10)
    pdf.multi_cell(0, 5, "Thank you for your purchase! Visit again.", align="C")

    filename = f"{name}_invoice.pdf"
    pdf.output(filename)
    messagebox.showinfo("Success", f"Invoice saved as {filename}")

    save_invoice_csv(name, invoice_items, total_amount, gst, final_amount)
    update_stock_after_sale()
    print_invoice(filename)

    invoice_items.clear()
    tree.delete(*tree.get_children())
    customer_name.delete(0, tk.END)

# ------------------- Reports -------------------
def show_sales_report():
    try:
        with open("sales.csv", "r") as file:
            reader = csv.reader(file)
            report = ""
            for row in reader:
                report += f"Date: {row[0]}, Customer: {row[1]}, Item: {row[2]}, Qty: {row[4]}, Total: {row[5]}, GST: {row[6]}, Final: {row[7]}\n"
        if report == "":
            report = "No sales data found."
        report_window = tk.Toplevel(root)
        report_window.title("Sales Report")
        text = tk.Text(report_window, width=100, height=30, font=("Segoe UI", 11))
        text.pack()
        text.insert(tk.END, report)
    except FileNotFoundError:
        messagebox.showerror("Error", "No sales data found.")

def show_daily_sales_report():
    today_str = datetime.now().strftime("%Y-%m-%d")
    if not os.path.exists("sales.csv"):
        messagebox.showerror("Error", "No sales data found.")
        return
    daily_sales = []
    with open("sales.csv", "r") as file:
        reader = csv.reader(file)
        for row in reader:
            if row[0].startswith(today_str):
                daily_sales.append(row)
    report_window = tk.Toplevel(root)
    report_window.title(f"Daily Sales Report - {today_str}")
    text = tk.Text(report_window, width=100, height=30, font=("Segoe UI", 11))
    text.pack()
    if daily_sales:
        report_text = ""
        for row in daily_sales:
            report_text += f"Time: {row[0]}, Customer: {row[1]}, Item: {row[2]}, Qty: {row[4]}, Total: {row[5]}, GST: {row[6]}, Final: {row[7]}\n"
        text.insert(tk.END, report_text)
    else:
        text.insert(tk.END, "No sales found for today.")

def show_monthly_summary():
    if not os.path.exists("sales.csv"):
        messagebox.showerror("Error", "No sales data found.")
        return
    monthly_data = defaultdict(lambda: {"total_sales": 0, "total_gst": 0})
    with open("sales.csv", "r") as file:
        reader = csv.reader(file)
        for row in reader:
            month = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S").strftime("%Y-%m")
            total = float(row[5])
            gst = float(row[6])
            monthly_data[month]["total_sales"] += total
            monthly_data[month]["total_gst"] += gst
    summary_window = tk.Toplevel(root)
    summary_window.title("Monthly Summary Report")
    text = tk.Text(summary_window, width=60, height=20, font=("Segoe UI", 11))
    text.pack()
    text.insert(tk.END, f"{'Month':<10}{'Total Sales':<15}{'Total GST':<15}\n")
    text.insert(tk.END, "-"*45 + "\n")
    for month, data in sorted(monthly_data.items()):
        text.insert(tk.END, f"{month:<10}{data['total_sales']:<15.2f}{data['total_gst']:<15.2f}\n")

# ------------------- Product Management -------------------
def add_product(name, price, stock):
    products[name] = {"price": price, "stock": stock}
    with open("products.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Item Name", "Price", "Stock"])
        for n, data in products.items():
            writer.writerow([n, data["price"], data["stock"]])
    item_name['values'] = list(products.keys())

def manage_products():
    win = tk.Toplevel(root)
    win.title("Manage Products")
    tk.Label(win, text="Item Name").grid(row=0, column=0, padx=5, pady=5)
    name_entry = tk.Entry(win)
    name_entry.grid(row=0, column=1, padx=5, pady=5)
    tk.Label(win, text="Price").grid(row=1, column=0, padx=5, pady=5)
    price_entry = tk.Entry(win)
    price_entry.grid(row=1, column=1, padx=5, pady=5)
    tk.Label(win, text="Stock").grid(row=2, column=0, padx=5, pady=5)
    stock_entry = tk.Entry(win)
    stock_entry.grid(row=2, column=1, padx=5, pady=5)
    def save_product():
        name = name_entry.get()
        try:
            price = float(price_entry.get())
            stock = int(stock_entry.get())
            add_product(name, price, stock)
            messagebox.showinfo("Success", f"{name} saved with price {price} and stock {stock}")
            win.destroy()
        except ValueError:
            messagebox.showerror("Error", "Enter valid price and stock")
    tk.Button(win, text="Save Product", command=save_product,
              bg="#4a7abc", fg="white", font=("Arial", 11, "bold")).grid(row=3, column=0, columnspan=2, pady=10)

def add_stock_gui():
    win = tk.Toplevel(root)
    win.title("Add Stock")
    tk.Label(win, text="Item Name").grid(row=0, column=0, padx=5, pady=5)
    name_entry = ttk.Combobox(win, values=list(products.keys()))
    name_entry.grid(row=0, column=1, padx=5, pady=5)
    name_entry.set("Select Item")
    tk.Label(win, text="Quantity to Add").grid(row=1, column=0, padx=5, pady=5)
    qty_entry = tk.Entry(win)
    qty_entry.grid(row=1, column=1, padx=5, pady=5)
    def save_stock():
        name = name_entry.get()
        try:
            qty = int(qty_entry.get())
            if name in products:
                products[name]["stock"] += qty
                with open("products.csv", "w", newline="") as file:
                    writer = csv.writer(file)
                    writer.writerow(["Item Name", "Price", "Stock"])
                    for n, data in products.items():
                        writer.writerow([n, data["price"], data["stock"]])
                messagebox.showinfo("Success", f"{qty} units added to {name}")
                win.destroy()
            else:
                messagebox.showerror("Error", "Select a valid item")
        except ValueError:
            messagebox.showerror("Error", "Enter valid quantity")
    tk.Button(win, text="Add Stock", command=save_stock,
              bg="#4a7abc", fg="white", font=("Arial", 11, "bold")).grid(row=2, column=0, columnspan=2, pady=10)

# ------------------- GUI -------------------
root = tk.Tk()
root.title("Modern POS & Billing System")
root.geometry("950x650")
root.configure(bg="#f5f5f5")

# ---------- Customer & Item Entry ----------
tk.Label(root, text="Customer Name", bg="#f5f5f5", font=("Segoe UI", 11, "bold")).grid(row=0, column=0, padx=5, pady=5)
customer_name = tk.Entry(root, font=("Segoe UI", 11))
customer_name.grid(row=0, column=1, padx=5, pady=5)

tk.Label(root, text="Item Name", bg="#f5f5f5", font=("Segoe UI", 11, "bold")).grid(row=1, column=0, padx=5, pady=5)
item_name = ttk.Combobox(root, values=list(products.keys()), font=("Segoe UI", 11))
item_name.grid(row=1, column=1, padx=5, pady=5)
item_name.set("Select Item")
item_name.bind("<<ComboboxSelected>>", update_price)

tk.Label(root, text="Price", bg="#f5f5f5", font=("Segoe UI", 11, "bold")).grid(row=1, column=2, padx=5, pady=5)
item_price = tk.Entry(root, font=("Segoe UI", 11))
item_price.grid(row=1, column=3, padx=5, pady=5)

tk.Label(root, text="Quantity", bg="#f5f5f5", font=("Segoe UI", 11, "bold")).grid(row=1, column=4, padx=5, pady=5)
item_quantity = tk.Entry(root, font=("Segoe UI", 11))
item_quantity.grid(row=1, column=5, padx=5, pady=5)

# ---------- Table ----------
table_frame = tk.Frame(root, bg="#d9d9d9", bd=2, relief="groove")
table_frame.grid(row=2, column=0, columnspan=6, padx=10, pady=10, sticky="nsew")
columns = ("Item", "Price", "Qty", "Total")
tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=12)
tree.pack(fill="both", expand=True)

style = ttk.Style()
style.theme_use('clam')
style.configure("Treeview", background="#f0f0f0", foreground="black", rowheight=25,
                fieldbackground="#f0f0f0", font=("Segoe UI", 11))
style.configure("Treeview.Heading", font=("Segoe UI", 12, "bold"), foreground="white", background="#4a7abc")
tree.tag_configure('evenrow', background="#e8f0ff")
tree.tag_configure('oddrow', background="#ffffff")

# ---------- Buttons ----------
button_params = {"bg": "#4a7abc", "fg": "white", "font": ("Segoe UI", 11, "bold"), "width": 18, "height":1}

tk.Button(root, text="Add Item", command=add_item, **button_params).grid(row=1, column=6, padx=5, pady=5)
tk.Button(root, text="Generate Invoice", command=generate_invoice, **button_params).grid(row=3, column=0, columnspan=2, pady=10)
tk.Button(root, text="Show Sales Report", command=show_sales_report, **button_params).grid(row=3, column=2, columnspan=2, pady=10)
tk.Button(root, text="Daily Sales Report", command=show_daily_sales_report, **button_params).grid(row=3, column=4, columnspan=2, pady=10)
tk.Button(root, text="Monthly Summary", command=show_monthly_summary, **button_params).grid(row=4, column=0, columnspan=2, pady=10)
tk.Button(root, text="Manage Products", command=manage_products, **button_params).grid(row=4, column=2, columnspan=2, pady=10)
tk.Button(root, text="Add Stock", command=add_stock_gui, **button_params).grid(row=4, column=4, columnspan=2, pady=10)

root.mainloop()
