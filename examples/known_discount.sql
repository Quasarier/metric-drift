SELECT SUM(cents - discount)
FROM orders
WHERE day >= '2026-01-01' AND day < '2026-02-01' AND status = 'paid' AND discount IS NOT NULL;
