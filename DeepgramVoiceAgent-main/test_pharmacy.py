from pharmacy_functions import (
    get_drug_info,
    place_order,
    lookup_order,
    cancel_order
)


print("\n===== PHARMACY FUNCTION TESTS =====\n")


# Test 1: Valid medicine
print("Test 1: Valid medicine")
print(get_drug_info("aspirin"))


# Test 2: Invalid medicine
print("\nTest 2: Invalid medicine")
print(get_drug_info("unknownmedicine"))


# Test 3: Valid order
print("\nTest 3: Valid order")
order = place_order(
    "Test Customer",
    "aspirin",
    2
)
print(order)


# Test 4: Invalid quantity
print("\nTest 4: Invalid quantity")
print(place_order(
    "Test Customer",
    "aspirin",
    -2
))


# Test 5: Order lookup
print("\nTest 5: Order lookup")

if isinstance(order, dict) and order.get("success"):
    order_id = order["order_id"]
    print(lookup_order(order_id))


# Test 6: Cancel order
print("\nTest 6: Cancel order")

if isinstance(order, dict) and order.get("success"):
    print(cancel_order(order_id))


# Test 7: Cancel again
print("\nTest 7: Cancel already cancelled order")
if isinstance(order, dict) and order.get("success"):
    print(cancel_order(order_id))


print("\n===== TESTING COMPLETE =====")