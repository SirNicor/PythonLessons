INSERT INTO genres (name) VALUES
('Action'), ('Drama'), ('Comedy'), ('Sci-Fi'), ('Thriller')
ON CONFLICT DO NOTHING;

INSERT INTO halls (name, capacity) VALUES
('Hall 1', 100), ('Hall 2', 80), ('IMAX', 150)
ON CONFLICT DO NOTHING;

INSERT INTO movies (title, year, duration, rating, description, poster_url) VALUES
('Inception', 2010, 148, 8.8, 'Dream thief', 'https://cdn.example.com/posters/inception.jpg'),
('The Dark Knight', 2008, 152, 9.0, 'Batman vs Joker', 'https://cdn.example.com/posters/dark_knight.jpg'),
('Interstellar', 2014, 169, 8.6, 'Wormhole travel', 'https://cdn.example.com/posters/interstellar.jpg'),
('The Matrix', 1999, 136, 8.7, 'Reality is illusion', 'https://cdn.example.com/posters/matrix.jpg'),
('Pulp Fiction', 1994, 154, 8.9, 'Interwoven stories', 'https://cdn.example.com/posters/pulp_fiction.jpg'),
('Fight Club', 1999, 139, 8.8, 'Underground club', 'https://cdn.example.com/posters/fight_club.jpg'),
('Forrest Gump', 1994, 142, 8.8, 'Simple man story', 'https://cdn.example.com/posters/forrest_gump.jpg'),
('The Shawshank Redemption', 1994, 142, 9.3, 'Prison escape', 'https://cdn.example.com/posters/shawshank.jpg'),
('The Godfather', 1972, 175, 9.2, 'Mafia family', 'https://cdn.example.com/posters/godfather.jpg'),
('Goodfellas', 1990, 146, 8.7, 'Gangster story', 'https://cdn.example.com/posters/goodfellas.jpg');

INSERT INTO movie_genres (movie_id, genre_id) VALUES
(1,1),(1,4),(2,1),(2,5),(3,4),(3,2),(4,1),(4,4),(5,2),(5,5),
(6,2),(6,5),(7,2),(7,3),(8,2),(9,2),(10,2),(10,5)
ON CONFLICT DO NOTHING;

INSERT INTO screenings (movie_id, hall_id, start_time, price) VALUES
(1,1,'2026-12-01 14:00:00',350.00),(1,2,'2026-12-01 18:00:00',400.00),
(2,3,'2026-12-01 20:00:00',500.00),(3,1,'2026-12-02 15:00:00',350.00),
(4,2,'2026-12-02 19:00:00',400.00),(5,3,'2026-12-03 21:00:00',500.00),
(6,1,'2026-12-04 16:00:00',350.00),(7,2,'2026-12-05 17:00:00',400.00),
(8,3,'2026-12-06 20:00:00',500.00),(9,1,'2026-12-07 14:00:00',350.00);

INSERT INTO tickets (screening_id, seat_number, customer_email, status) VALUES
(1,'A1','u1@x.com','paid'),(1,'A2','u2@x.com','booked'),(1,'A3','u3@x.com','paid'),
(2,'B1','u4@x.com','paid'),(2,'B2','u5@x.com','booked'),(3,'C1','u6@x.com','paid'),
(3,'C2','u7@x.com','paid'),(3,'C3','u8@x.com','booked'),(4,'A1','u9@x.com','paid'),
(4,'A2','u10@x.com','cancelled');