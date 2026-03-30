# models/product.py
# product model - stores all info about a product

from dataclasses import dataclass, field


@dataclass
class Product:
    product_id: str
    name: str
    price: float
    stock: int
    reserved: int = 0  # how much stock is reserved by carts right now

    # available = total stock minus what's reserved
    @property
    def available_stock(self):
        return self.stock - self.reserved

    def __str__(self):
        return (
            f"[{self.product_id}] {self.name} | "
            f"Price: Rs.{self.price:.2f} | "
            f"Stock: {self.stock} | "
            f"Reserved: {self.reserved} | "
            f"Available: {self.available_stock}"
        )
