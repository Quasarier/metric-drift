SELECT SUM(cents - COALESCE(discount, 0))
FROM orders JOIN tags ON orders.id = tags.order_id
WHERE day >= '2026-01-01' AND day < '2026-02-01';
