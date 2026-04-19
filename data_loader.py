import json
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')

def load_json_file(filename):
    filepath = os.path.join(DATA_DIR, filename)
    if not os.path.exists(filepath):
        return []
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def load_text_file(filename):
    filepath = os.path.join(DATA_DIR, filename)
    if not os.path.exists(filepath):
        return ""
    with open(filepath, 'r', encoding='utf-8') as f:
        return f.read()

# Eagerly load into memory for our mocked environment
CUSTOMERS = {c['email']: c for c in load_json_file('customers.json')}
ORDERS = {o['order_id']: o for o in load_json_file('orders.json')}
PRODUCTS = {p['product_id']: p for p in load_json_file('products.json')}
TICKETS = load_json_file('tickets.json')[:12]
KNOWLEDGE_BASE = load_text_file('knowledge-base.md')

# Helper functions for the tools
def fetch_order(order_id: str):
    return ORDERS.get(order_id)

def fetch_customer(email: str):
    return CUSTOMERS.get(email)

def fetch_product(product_id: str):
    return PRODUCTS.get(product_id)
