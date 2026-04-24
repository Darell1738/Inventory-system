from database import users_database, find_user_by_email

class AuthController:
  
    @staticmethod
    def register(data):
       
        required_fields = ["firstname", "lastname", "email", "password", "role"]
        for field in required_fields:
            if field not in data:
                return {"error": f"Missing {field}"}, 400

        if find_user_by_email(data["email"]):
            return {"error": "Email already registered"}, 400

        new_user = {
            "id": len(users_database) + 1,  
            "firstname": data["firstname"],
            "lastname": data["lastname"],
            "email": data["email"],
            "password": data["password"],
            "role": data["role"].lower()
        }
        
        users_database.append(new_user)
        
        return {
            "message": f"Welcome {new_user['firstname']}! Registered as {new_user['role']}."
        }, 201
    
    @staticmethod
    def login(data):
        """Login a user"""
        email = data.get("email")
        password = data.get("password")

        for user in users_database:
            if user["email"] == email and user["password"] == password:
                return {
                    "message": "Login successful!",
                    "user_role": user["role"],
                    "full_name": f"{user['firstname']} {user['lastname']}",
                    "access_token": user["email"]  
                }, 200

        return {"error": "Invalid email or password"}, 401