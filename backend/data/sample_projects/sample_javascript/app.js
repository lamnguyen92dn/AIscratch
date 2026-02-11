
// Sample JavaScript code with intentional errors

function calculateTotal(items) {
  // Error: Using == instead of ===
  if (items == null) {
    return 0;
  }
  
  let total = 0;
  // Error: No bounds checking
  for (let i = 0; i <= items.length; i++) {
    total += items[i];
  }
  return total;
}

function processUser(user) {
  // Error: Undefined variable
  console.log(undefinedVariable);
  
  // Error: eval usage (security)
  eval(user.code);
  
  return user;
}

// Error: Unused variable
const unusedVar = 42;

// Error: Comparison with itself
function checkValue(x) {
  if (x === x) {
    return true;
  }
}

// Error: Hardcoded credentials
const API_KEY = "sk_live_abcdef123456";
const PASSWORD = "password123";

// Error: No error handling
function riskyOperation() {
  const data = JSON.parse(userInput);
  return data.value;
}

// Error: Infinite loop potential
function waitForCondition() {
  while (true) {
    // No break condition
    doSomething();
  }
}
