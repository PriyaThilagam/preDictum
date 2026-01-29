"""
Sample E-commerce Application
This is example code that PreDictum will analyze
"""

class UserAuthentication:
    """Handles user login and authentication"""

    def validate_password(self, username, password):
        # Security-sensitive function
        if len(password) < 8:
            return False

        checks = 0
        if any(c.isupper() for c in password):
            checks += 1
        if any(c.islower() for c in password):
            checks += 1
        if any(c.isdigit() for c in password):
            checks += 1

        return checks >= 2

    def login_user(self, username, password):
        if not username or not password:
            return None

        if len(username) < 3:
            return None

        if not self.validate_password(username, password):
            return None

        if username == "admin":
            if password == "admin123":  # Bad practice!
                return "admin_token"
            else:
                return None
        else:
            if self.check_database(username, password):
                return "user_token"
            else:
                return None

    def check_database(self, username, password):
        return True


class OrderProcessor:
    """Processes customer orders"""

    def __init__(self):
        self.auth = UserAuthentication()

    def process_order(self, user_token, items, payment_info):
        if not user_token:
            return {"error": "Not authenticated"}

        if not items or len(items) == 0:
            return {"error": "No items"}

        total = 0
        for item in items:
            if "price" in item and "quantity" in item:
                if item["price"] > 0 and item["quantity"] > 0:
                    total += item["price"] * item["quantity"]
                else:
                    return {"error": "Invalid item"}
            else:
                return {"error": "Missing price or quantity"}

        if total > 10000:
            if not self.verify_large_order(user_token):
                return {"error": "Large order verification failed"}

        if not self.validate_payment(payment_info):
            return {"error": "Payment validation failed"}

        if not self.check_inventory(items):
            return {"error": "Insufficient inventory"}

        result = self.charge_payment(payment_info, total)
        if not result:
            return {"error": "Payment failed"}

        return {"success": True, "total": total}

    def verify_large_order(self, token):
        return True

    def validate_payment(self, payment_info):
        if not payment_info:
            return False
        if "card_number" not in payment_info:
            return False
        if "cvv" not in payment_info:
            return False
        return True

    def check_inventory(self, items):
        return True

    def charge_payment(self, payment_info, amount):
        return True


class ReportGenerator:
    """Generates business reports"""

    def __init__(self):
        self.processor = OrderProcessor()

    def generate_sales_report(self, start_date, end_date):
        orders = self.fetch_orders(start_date, end_date)

        total_sales = 0
        for order in orders:
            total_sales += order.get("total", 0)

        return {
            "period": f"{start_date} to {end_date}",
            "total_sales": total_sales,
            "order_count": len(orders)
        }

    def fetch_orders(self, start_date, end_date):
        return []
