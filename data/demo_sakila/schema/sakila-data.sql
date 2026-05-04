INSERT INTO `city` (`city_id`, `city`) VALUES (1, 'Pune'), (2, 'Bengaluru');
INSERT INTO `address` (`address_id`, `address`, `city_id`) VALUES (1, 'Main Street', 1), (2, 'MG Road', 2);
INSERT INTO `customer` (`customer_id`, `address_id`, `first_name`, `last_name`, `email`, `active`, `profile`, `created_at`)
VALUES
  (1, 1, 'Asha', 'Rao', 'asha@example.com', 1, JSON_OBJECT('city', 'Pune'), NOW()),
  (2, 2, 'Vikram', 'Shah', 'vikram@example.com', 1, JSON_OBJECT('city', 'Bengaluru'), NOW());
INSERT INTO `film` (`film_id`, `title`, `rating`) VALUES (1, 'Migration Story', 'PG');
INSERT INTO `actor` (`actor_id`, `name`) VALUES (1, 'Ada Lovelace'), (2, 'Grace Hopper');
INSERT INTO `film_actor` (`actor_id`, `film_id`) VALUES (1, 1), (2, 1);
INSERT INTO `inventory` (`inventory_id`, `film_id`) VALUES (1, 1);
INSERT INTO `rental` (`rental_id`, `inventory_id`, `customer_id`, `rental_date`) VALUES (1, 1, 1, NOW());
INSERT INTO `payment` (`payment_id`, `customer_id`, `amount`, `payment_date`) VALUES (1, 1, 125.00, NOW());
INSERT INTO `orders` (`order_id`, `customer_id`, `status`, `created_on`) VALUES (1, 1, 'new', '0000-00-00');
