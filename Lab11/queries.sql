-- Пример специфичного Postgres запроса с ILIKE
SELECT * FROM movies WHERE title ILIKE '%inception%';

-- EXPLAIN ANALYZE (только Postgres)
EXPLAIN ANALYZE SELECT * FROM movies WHERE title = 'Inception';

-- Остальные запросы из queries.sql остаются прежними
SELECT m.title, COUNT(t.id) AS ticket_count
FROM movies m
JOIN screenings s ON m.id = s.movie_id
JOIN tickets t ON s.id = t.screening_id
WHERE t.status != 'cancelled'
GROUP BY m.id;