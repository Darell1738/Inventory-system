from flask import Flask, jsonify, request
import database as db
from api_service import fetch_product_by_barcode, search_product_by_name
from auth_routes import auth_bp, token_required, role_required

app = Flask(__name__)

# Register the authentication blueprint
app.register_blueprint(auth_bp, url_prefix='/auth')

# ============ HELPER FUNCTIONS ============

def find_item(item_id):
    """Loops through inventory and returns item with matching id"""
    for item in db.inventory:
        if item["id"] == item_id:
            return item
    return None

# ============ INVENTORY ROUTES (Protected) ============

# GET all items - accessible by authenticated users with role 'viewer' or higher
@app.route("/inventory", methods=["GET"])
@token_required
@role_required(['admin', 'manager', 'cashier', 'viewer'])
def get_all_items(current_user):
    return jsonify(db.inventory), 200

# GET single item - accessible by authenticated users
@app.route("/inventory/<int:item_id>", methods=["GET"])
@token_required
@role_required(['admin', 'manager', 'cashier', 'viewer'])
def get_item(current_user, item_id):
    item = find_item(item_id)
    
    if item is None:
        return jsonify({"error": f"Item with id {item_id} not found"}), 404
    
    return jsonify(item), 200

# POST - add new item - only admin and manager
@app.route("/inventory", methods=["POST"])
@token_required
@role_required(['admin', 'manager'])
def add_item(current_user):
    data = request.get_json()
    
    if not data or "product_name" not in data:
        return jsonify({"error": "product_name is required"}), 400
    
    new_item = {
        "id": db.get_next_id(),
        "barcode": data.get("barcode", "N/A"),
        "product_name": data["product_name"],
        "brands": data.get("brands", "Unknown"),
        "ingredients_text": data.get("ingredients_text", "N/A"),
        "category": data.get("category", "Uncategorized"),
        "price": data.get("price", 0.0),
        "stock_quantity": data.get("stock_quantity", 0),
        "created_by": current_user["email"],
        "created_at": __import__('datetime').datetime.now().isoformat()
    }
    
    db.inventory.append(new_item)
    return jsonify(new_item), 201

# PATCH - update item - only admin and manager
@app.route("/inventory/<int:item_id>", methods=["PATCH"])
@token_required
@role_required(['admin', 'manager'])
def update_item(current_user, item_id):
    item = find_item(item_id)
    
    if item is None:
        return jsonify({"error": f"Item with id {item_id} not found"}), 404
    
    data = request.get_json()
    
    if not data:
        return jsonify({"error": "No update data provided"}), 400
    
    allowed_fields = ["product_name", "brands", "ingredients_text", "category", "price", "stock_quantity", "barcode"]
    
    for field in allowed_fields:
        if field in data:
            item[field] = data[field]
    
    item["updated_by"] = current_user["email"]
    item["updated_at"] = __import__('datetime').datetime.now().isoformat()
    
    return jsonify(item), 200

# DELETE - remove item - only admin
@app.route("/inventory/<int:item_id>", methods=["DELETE"])
@token_required
@role_required(['admin'])
def delete_item(current_user, item_id):
    item = find_item(item_id)
    
    if item is None:
        return jsonify({"error": f"Item with id {item_id} not found"}), 404
    
    db.inventory.remove(item)
    return jsonify({
        "message": f"Item {item_id} deleted successfully",
        "deleted_by": current_user["email"]
    }), 200

# ============ OPENFOODFACT ROUTES (Public search, no auth needed) ============

@app.route("/inventory/search/barcode/<barcode>", methods=["GET"])
def search_by_barcode(barcode):
    product = fetch_product_by_barcode(barcode)
    
    if product is None:
        return jsonify({"error": f"No product found for barcode {barcode}"}), 404
    
    return jsonify(product), 200

@app.route("/inventory/search/name/<name>", methods=["GET"])
def search_by_name(name):
    results = search_product_by_name(name)
    
    if not results:
        return jsonify({"error": f"No products found for '{name}'"}), 404
    
    return jsonify(results), 200

# ============ STATS ROUTE (Admin only) ============

@app.route("/inventory/stats", methods=["GET"])
@token_required
@role_required(['admin'])
def get_inventory_stats(current_user):
    """Get inventory statistics (admin only)"""
    total_items = len(db.inventory)
    total_value = sum(item["price"] * item["stock_quantity"] for item in db.inventory)
    low_stock = [item for item in db.inventory if item["stock_quantity"] < 10]
    
    return jsonify({
        "total_items": total_items,
        "total_inventory_value": round(total_value, 2),
        "low_stock_items": len(low_stock),
        "low_stock_details": low_stock[:5]  # Show first 5 low stock items
    }), 200

if __name__ == "__main__":
    app.run(debug=True)