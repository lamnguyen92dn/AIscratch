
# Sample Python code with intentional errors

def calculate_average(numbers):
    # Error: Division by zero if list is empty
    return sum(numbers) / len(numbers)

def process_data(data):
    # Error: Undefined variable
    result = undefined_variable + data
    return result

def unsafe_eval(user_input):
    # Security vulnerability: eval
    return eval(user_input)

class DataProcessor:
    def __init__(self):
        self.data = []
    
    def add_item(self, item):
        # Error: Unused variable
        temp = item * 2
        self.data.append(item)
    
    def get_item(self, index):
        # Error: No bounds checking
        return self.data[index]

# Error: Hardcoded credentials
API_KEY = "sk_live_1234567890"
PASSWORD = "admin123"

# Error: SQL injection vulnerability
def get_user(user_id):
    query = "SELECT * FROM users WHERE id = " + user_id
    return query
