# database.py
inventory = []
next_id = 1

# User database for authentication
users_database = []
next_user_id = 1

def get_next_id():
    global next_id
    current = next_id
    next_id += 1
    return current

def get_next_user_id():
    global next_user_id
    current = next_user_id
    next_user_id += 1
    return current

def find_user_by_email(email):
    for user in users_database:
        if user["email"] == email:
            return user
    return None

def find_user_by_id(user_id):
    for user in users_database:
        if user["id"] == user_id:
            return user
    return None