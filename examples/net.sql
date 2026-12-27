SELECT SUM(cents - COALESCE(discount, 0))
FROM orders
WHERE day >= '2026-01-01' AND day < '2026-02-01' AND status = 'paid';
