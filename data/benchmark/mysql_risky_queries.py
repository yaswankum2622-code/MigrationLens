QUERIES = [
    "SELECT JSON_EXTRACT(customer.profile, '$.city') FROM customer",
    "SELECT * FROM customer LIMIT 20, 10",
    "SELECT GROUP_CONCAT(name) FROM actor",
    "SELECT * FROM `orders` WHERE created_on = '0000-00-00'",
    "CALL rewards.calculate_tier(1)",
]
