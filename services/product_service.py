# services/product_service.py
# handles all product related stuff - adding, viewing, updating stock

from models.product import Product
from data import store
from core import audit_logger


def add_product(pid, name, price, stock):
    # check for duplicate product id
    if pid in store.products:
        return {"ok": False, "msg": "Product ID " + pid + " already exists"}

    if stock < 0:
        return {"ok": False, "msg": "Stock cant be negative"}

    if price <= 0:
        return {"ok": False, "msg": "Price must be more than 0"}

    p = Product(product_id=pid, name=name, price=price, stock=stock)
    store.products[pid] = p
    audit_logger.log("PRODUCT ADDED: " + pid + " name=" + name + " stock=" + str(stock) + " price=" + str(price))
    return {"ok": True, "msg": "Product " + name + " added", "product": p}


def update_stock(pid, new_stock):
    if pid not in store.products:
        return {"ok": False, "msg": "Product not found: " + pid}

    if new_stock < 0:
        return {"ok": False, "msg": "Stock cant be negative"}

    p = store.products[pid]
    old = p.stock
    p.stock = new_stock
    audit_logger.log("STOCK UPDATED: " + pid + " " + str(old) + " -> " + str(new_stock))
    return {"ok": True, "msg": "Stock updated from " + str(old) + " to " + str(new_stock)}


def get_product(pid):
    return store.products.get(pid)


def view_all_products():
    if not store.products:
        print("No products added yet.")
        return
    print("\n========== PRODUCTS ==========")
    for p in store.products.values():
        extra = ""
        if p.available_stock <= 0:
            extra = "  [OUT OF STOCK]"
        elif p.available_stock <= 3:
            extra = "  [LOW STOCK]"
        print("  " + str(p) + extra)
    print("==============================")


def low_stock_alert(threshold=3):
    # show products that are running low
    alerts = [p for p in store.products.values() if p.available_stock <= threshold]
    if not alerts:
        print("All products have enough stock (above " + str(threshold) + ")")
        return
    print("\nLOW STOCK ALERT (threshold = " + str(threshold) + "):")
    for p in alerts:
        if p.available_stock <= 0:
            msg = "OUT OF STOCK"
        else:
            msg = "only " + str(p.available_stock) + " left"
        print("  [" + p.product_id + "] " + p.name + " - " + msg)
