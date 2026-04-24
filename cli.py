import requests
import getpass

BASE_URL = "http://127.0.0.1:5000"
auth_token = None
current_user = None

def print_item(item):
    print()
    print(f"  ID          : {item.get('id')}")
    print(f"  Product Name: {item.get('product_name')}")
    print(f"  Brand       : {item.get('brands')}")
    print(f"  Barcode     : {item.get('barcode')}")
    print(f"  Category    : {item.get('category')}")
    print(f"  Price       : ${item.get('price')}")
    print(f"  Stock       : {item.get('stock_quantity')} units")
    print(f"  Ingredients : {item.get('ingredients_text')}")
    print()

def login():
    global auth_token, current_user
    print("\n=== LOGIN ===")
    email = input("Email: ").strip()
    password = getpass.getpass("Password: ")
    
    try:
        response = requests.post(f"{BASE_URL}/auth/login", json={
            "email": email,
            "password": password
        })
        
        if response.status_code == 200:
            data = response.json()
            auth_token = data["access_token"]
            current_user = data["user"]
            print(f"\nWelcome {current_user['firstname']} {current_user['lastname']}!")
            print(f"   Role: {current_user['role']}")
            return True
        else:
            print(f"\nError: {response.json().get('error')}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("Could not connect to server. Make sure app.py is running!")
        return False

def get_headers():
    return {"Authorization": f"Bearer {auth_token}"}

def view_all_inventory():
    try:
        response = requests.get(f"{BASE_URL}/inventory", headers=get_headers())
        
        if response.status_code == 401:
            print("Please login first!")
            return False
        
        items = response.json()
        
        if len(items) == 0:
            print("No items in inventory.")
            return
        
        print("\n" + "-" * 50)
        print("INVENTORY LIST")
        print("-" * 50)
        
        for item in items:
            print_item(item)
            print("-" * 50)
        return True
            
    except requests.exceptions.ConnectionError:
        print("Could not connect to server.")
        return False

def view_single_item():
    item_id = input("Enter item ID: ")
    
    if not item_id.isdigit():
        print("Please enter a valid number.")
        return
    
    try:
        response = requests.get(f"{BASE_URL}/inventory/{item_id}", headers=get_headers())
        
        if response.status_code == 200:
            print_item(response.json())
        elif response.status_code == 401:
            print("Please login first!")
        else:
            print(f"Error: {response.json().get('error')}")
            
    except requests.exceptions.ConnectionError:
        print("Could not connect to the server.")

def add_item():
    print("\nEnter the new item details below.")
    print("(just press Enter to skip optional fields)\n")
    
    product_name = input("Product Name (required): ").strip()
    
    if product_name == "":
        print("Product name can't be empty!")
        return
    
    barcode = input("Barcode: ").strip() or "N/A"
    brands = input("Brand: ").strip() or "Unknown"
    category = input("Category: ").strip() or "Uncategorized"
    ingredients = input("Ingredients: ").strip() or "N/A"
    
    try:
        price = float(input("Price (e.g. 2.99): ").strip() or 0)
    except ValueError:
        print("Invalid price, setting to 0.")
        price = 0.0
    
    try:
        stock = int(input("Stock Quantity: ").strip() or 0)
    except ValueError:
        print("Invalid quantity, setting to 0.")
        stock = 0
    
    new_item = {
        "product_name": product_name,
        "barcode": barcode,
        "brands": brands,
        "category": category,
        "ingredients_text": ingredients,
        "price": price,
        "stock_quantity": stock
    }
    
    try:
        response = requests.post(f"{BASE_URL}/inventory", json=new_item, headers=get_headers())
        
        if response.status_code == 201:
            print("\nItem added successfully!")
            print_item(response.json())
        elif response.status_code == 401:
            print("Please login first!")
        elif response.status_code == 403:
            print("You don't have permission to add items!")
        else:
            print(f"Error: {response.json().get('error')}")
            
    except requests.exceptions.ConnectionError:
        print("Could not connect to the server.")

def update_item():
    item_id = input("Enter item ID to update: ")
    
    if not item_id.isdigit():
        print("Please enter a valid number.")
        return
    
    print("\nEnter new values (press Enter to skip):")
    
    updates = {}
    
    new_price = input("New price: ").strip()
    if new_price:
        try:
            updates["price"] = float(new_price)
        except ValueError:
            print("Invalid price, skipping.")
    
    new_stock = input("New stock quantity: ").strip()
    if new_stock:
        try:
            updates["stock_quantity"] = int(new_stock)
        except ValueError:
            print("Invalid quantity, skipping.")
    
    new_name = input("New product name: ").strip()
    if new_name:
        updates["product_name"] = new_name
    
    new_category = input("New category: ").strip()
    if new_category:
        updates["category"] = new_category
    
    if len(updates) == 0:
        print("Nothing to update.")
        return
    
    try:
        response = requests.patch(f"{BASE_URL}/inventory/{item_id}", json=updates, headers=get_headers())
        
        if response.status_code == 200:
            print("\nItem updated!")
            print_item(response.json())
        elif response.status_code == 401:
            print("Please login first!")
        elif response.status_code == 403:
            print("You don't have permission to update items!")
        else:
            print(f"Error: {response.json().get('error')}")
            
    except requests.exceptions.ConnectionError:
        print("Could not connect to the server.")

def delete_item():
    item_id = input("Enter item ID to delete: ")
    
    if not item_id.isdigit():
        print("Please enter a valid number.")
        return
    
    confirm = input(f"Are you sure you want to delete item {item_id}? (yes/no): ").strip()
    
    if confirm != "yes":
        print("Cancelled.")
        return
    
    try:
        response = requests.delete(f"{BASE_URL}/inventory/{item_id}", headers=get_headers())
        
        if response.status_code == 200:
            print(response.json().get('message'))
        elif response.status_code == 401:
            print("Please login first!")
        elif response.status_code == 403:
            print("You don't have permission to delete items!")
        else:
            print(f"Error: {response.json().get('error')}")
            
    except requests.exceptions.ConnectionError:
        print("Could not connect to the server.")

def search_external_api():
    print("\nSearch OpenFoodFacts")
    print("1. Search by barcode")
    print("2. Search by product name")
    
    choice = input("Choose an option: ").strip()
    
    results = []
    
    try:
        if choice == "1":
            barcode = input("Enter barcode number: ").strip()
            response = requests.get(f"{BASE_URL}/inventory/search/barcode/{barcode}")
            
            if response.status_code == 200:
                results = [response.json()]
            else:
                print(f"Error: {response.json().get('error')}")
                return
                
        elif choice == "2":
            name = input("Enter product name to search: ").strip()
            response = requests.get(f"{BASE_URL}/inventory/search/name/{name}")
            
            if response.status_code == 200:
                results = response.json()
            else:
                print(f"Error: {response.json().get('error')}")
                return
        else:
            print("Invalid option.")
            return
            
    except requests.exceptions.ConnectionError:
        print("Could not connect to the server.")
        return
    
    print(f"\nFound {len(results)} result(s):\n")
    for i, product in enumerate(results, 1):
        print(f"  [{i}] {product.get('product_name')} - {product.get('brands')}")
        print(f"      Barcode : {product.get('barcode')}")
        print(f"      Category: {product.get('category')}")
        print()
    
    if not auth_token:
        print("You need to login to add items to inventory.")
        return
    
    add_it = input("Add one of these to inventory? Enter the number or 0 to cancel: ").strip()
    
    if not add_it.isdigit():
        return
    
    add_index = int(add_it)
    
    if add_index == 0 or add_index > len(results):
        return
    
    selected = results[add_index - 1]
    
    try:
        price = float(input("Set a price: $").strip() or 0)
    except ValueError:
        price = 0.0
    
    try:
        stock = int(input("Set stock quantity: ").strip() or 0)
    except ValueError:
        stock = 0
    
    selected["price"] = price
    selected["stock_quantity"] = stock
    
    try:
        response = requests.post(f"{BASE_URL}/inventory", json=selected, headers=get_headers())
        
        if response.status_code == 201:
            print("\nAdded to inventory!")
            print_item(response.json())
        elif response.status_code == 403:
            print("You don't have permission to add items!")
        else:
            print(f"Error: {response.json().get('error')}")
            
    except requests.exceptions.ConnectionError:
        print("Could not connect to the server.")

def view_stats():
    """View inventory statistics (admin only)"""
    try:
        response = requests.get(f"{BASE_URL}/inventory/stats", headers=get_headers())
        
        if response.status_code == 200:
            stats = response.json()
            print("\n" + "=" * 50)
            print("INVENTORY STATISTICS")
            print("=" * 50)
            print(f"Total Items: {stats['total_items']}")
            print(f"Total Value: ${stats['total_inventory_value']}")
            print(f"Low Stock Items: {stats['low_stock_items']}")
            
            if stats['low_stock_items'] > 0:
                print("\nLow Stock Alert:")
                for item in stats['low_stock_details']:
                    print(f"  - {item['product_name']}: {item['stock_quantity']} units left")
            print("=" * 50)
        elif response.status_code == 401:
            print("Please login first!")
        elif response.status_code == 403:
            print("Only admins can view statistics!")
        else:
            print(f"Error: {response.json().get('error')}")
            
    except requests.exceptions.ConnectionError:
        print("Could not connect to the server.")

def main():
    global auth_token, current_user
    
    print("\n====================================")
    print("  Inventory Management System")
    print("====================================")
    
    # First, ask for login
    if not login():
        print("\nExiting...")
        return
    
    while True:
        print("\nWhat do you want to do?")
        print("1. View all inventory")
        print("2. View a single item")
        print("3. Add a new item")
        print("4. Update an item")
        print("5. Delete an item")
        print("6. Search OpenFoodFacts API")
        print("7. View inventory stats (admin only)")
        print("8. Logout and exit")
        
        choice = input("\nEnter choice: ").strip()
        
        if choice == "1":
            view_all_inventory()
        elif choice == "2":
            view_single_item()
        elif choice == "3":
            add_item()
        elif choice == "4":
            update_item()
        elif choice == "5":
            delete_item()
        elif choice == "6":
            search_external_api()
        elif choice == "7":
            view_stats()
        elif choice == "8":
            print(f"Goodbye, {current_user['firstname']}!")
            break
        else:
            print("Invalid choice, try again.")

if __name__ == "__main__":
    main()