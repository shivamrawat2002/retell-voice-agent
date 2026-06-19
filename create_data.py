import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Products"

# ---------- Header ----------
headers = ["SKU", "Product Name", "Category", "Price (INR)", "Stock Status", "Description", "Rating"]
header_fill = PatternFill("solid", fgColor="1E3A5F")
header_font = Font(bold=True, color="FFFFFF", size=11)
header_alignment = Alignment(horizontal="center", vertical="center")

thin_border = Border(
    left=Side(style="thin", color="CCCCCC"),
    right=Side(style="thin", color="CCCCCC"),
    top=Side(style="thin", color="CCCCCC"),
    bottom=Side(style="thin", color="CCCCCC"),
)

for col_idx, header in enumerate(headers, start=1):
    cell = ws.cell(row=1, column=col_idx, value=header)
    cell.fill = header_fill
    cell.font = header_font
    cell.alignment = header_alignment
    cell.border = thin_border

ws.row_dimensions[1].height = 25

# ---------- Product Data ----------
products = [
    ("SKU001", "iPhone 15 Pro",         "Mobile",       134900, "In Stock",     "6.1-inch Super Retina XDR, A17 Pro chip, 48MP camera system",              4.8),
    ("SKU002", "iPhone 15",             "Mobile",        79900, "In Stock",     "6.1-inch Super Retina XDR, A16 Bionic chip, 12MP Dual camera",             4.7),
    ("SKU003", "Samsung Galaxy S24 Ultra","Mobile",     129999, "In Stock",     "6.8-inch QD-OLED, Snapdragon 8 Gen 3, 200MP AI camera, S Pen included",    4.8),
    ("SKU004", "OnePlus 12",            "Mobile",        64999, "Low Stock",    "6.82-inch LTPO AMOLED, Snapdragon 8 Gen 3, 50MP Hasselblad camera",        4.6),
    ("SKU005", "MacBook Air M2",        "Laptop",       114900, "In Stock",     "13.6-inch Liquid Retina, Apple M2 chip, 8GB RAM, 256GB SSD",               4.9),
    ("SKU006", "MacBook Pro M3 Pro",    "Laptop",       199900, "Low Stock",    "14-inch Liquid Retina XDR, Apple M3 Pro chip, 18GB RAM, 512GB SSD",        4.9),
    ("SKU007", "Dell XPS 15",           "Laptop",       165000, "In Stock",     "15.6-inch OLED Touch, Intel Core i7-13700H, 16GB RAM, 512GB SSD",          4.5),
    ("SKU008", "ASUS ROG Zephyrus G14", "Laptop",       119990, "In Stock",     "14-inch QHD, AMD Ryzen 9, RTX 4060, 16GB RAM, 1TB SSD – Gaming Laptop",    4.7),
    ("SKU009", "iPad Pro 12.9-inch",    "Tablet",       112900, "Out of Stock", "12.9-inch Liquid Retina XDR, Apple M2 chip, 128GB, Wi-Fi",                 4.8),
    ("SKU010", "Samsung Galaxy Tab S9", "Tablet",        72999, "In Stock",     "11-inch Dynamic AMOLED, Snapdragon 8 Gen 2, S Pen included",               4.6),
    ("SKU011", "Sony WH-1000XM5",       "Headphones",    29990, "In Stock",     "Industry-leading ANC, 30-hour battery, Bluetooth 5.2, LDAC support",       4.8),
    ("SKU012", "AirPods Pro 2nd Gen",   "Earphones",     24900, "In Stock",     "Active Noise Cancellation, Adaptive Audio, H2 chip, MagSafe charging",     4.7),
    ("SKU013", "Apple Watch Series 9",  "Smartwatch",    41900, "Low Stock",    "45mm Always-On Retina, S9 chip, Double Tap gesture, Health sensors",        4.8),
    ("SKU014", "Samsung Galaxy Watch 6","Smartwatch",    28999, "In Stock",     "44mm Super AMOLED, Exynos W930, Sleep coaching, Heart health",              4.5),
    ("SKU015", "Sony Bravia 55 OLED",   "Television",   149990, "In Stock",     "55-inch 4K OLED, XR Cognitive Processor, Google TV, Dolby Atmos",          4.7),
    ("SKU016", "LG 65-inch QNED TV",    "Television",   189990, "Out of Stock", "65-inch 4K QNED, α7 AI Processor Gen6, WebOS 23, Dolby Vision IQ",         4.6),
    ("SKU017", "Logitech MX Master 3S", "Accessories",    9995, "In Stock",     "Bluetooth wireless mouse, 8K DPI sensor, MagSpeed scroll wheel",            4.8),
    ("SKU018", "Apple Magic Keyboard",  "Accessories",    9900, "In Stock",     "Wireless keyboard with Touch ID, scissor mechanism, USB-C charging",        4.6),
    ("SKU019", "Bose QuietComfort 45",  "Headphones",    24900, "Low Stock",    "ANC wireless headphones, 24-hour battery, Bose App, Aware Mode",            4.6),
    ("SKU020", "GoPro HERO 12 Black",   "Camera",        45990, "In Stock",     "5.3K60 video, HyperSmooth 6.0, waterproof to 10m, TimeWarp 3.0",            4.7),
]

# Row colors
color_even = "F0F4FF"
color_odd  = "FFFFFF"
stock_colors = {
    "In Stock":     "27AE60",
    "Low Stock":    "F39C12",
    "Out of Stock": "E74C3C",
}

for row_idx, product in enumerate(products, start=2):
    bg_color = color_even if row_idx % 2 == 0 else color_odd
    row_fill = PatternFill("solid", fgColor=bg_color)

    for col_idx, value in enumerate(product, start=1):
        cell = ws.cell(row=row_idx, column=col_idx, value=value)
        cell.border = thin_border
        cell.alignment = Alignment(vertical="center", wrap_text=(col_idx == 6))

        if col_idx == 5:  # Stock Status – colored font
            status = value
            cell.font = Font(bold=True, color=stock_colors.get(status, "000000"))
            cell.fill = row_fill
        elif col_idx == 4:  # Price – formatted
            cell.number_format = '₹#,##0'
            cell.fill = row_fill
        else:
            cell.fill = row_fill

    ws.row_dimensions[row_idx].height = 40

# Column widths
col_widths = [10, 28, 14, 14, 14, 62, 8]
for i, width in enumerate(col_widths, start=1):
    ws.column_dimensions[get_column_letter(i)].width = width

# Freeze header row
ws.freeze_panes = "A2"

# Auto-filter
ws.auto_filter.ref = ws.dimensions

# ---------- Save ----------
import os
os.makedirs("data", exist_ok=True)
wb.save("data/products.xlsx")
print("[OK] data/products.xlsx created successfully with 20 products!")
