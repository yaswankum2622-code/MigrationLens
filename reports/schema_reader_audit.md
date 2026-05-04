# Schema Reader Audit

- Schema file parsed: `data\demo_sakila\schema\sakila-schema.sql`
- Table count: 10
- Column count: 34
- Views count: 1
- Routines count: 1

## Risky MySQL Schema Features

- AUTO_INCREMENT: city, address, customer, film, actor, inventory, rental, payment, orders
- DEFAULT CHARSET=utf8mb4: city, address, customer, film, actor, film_actor, inventory, rental, payment, orders
- ENGINE=InnoDB: city, address, customer, film, actor, film_actor, inventory, rental, payment, orders
- ENUM: film, orders
- JSON: customer
- TINYINT(1): customer

## Parsed Tables

| Table | Columns | Engine | Charset |
|---|---:|---|---|
| `city` | 2 | InnoDB | utf8mb4 |
| `address` | 3 | InnoDB | utf8mb4 |
| `customer` | 8 | InnoDB | utf8mb4 |
| `film` | 3 | InnoDB | utf8mb4 |
| `actor` | 2 | InnoDB | utf8mb4 |
| `film_actor` | 2 | InnoDB | utf8mb4 |
| `inventory` | 2 | InnoDB | utf8mb4 |
| `rental` | 4 | InnoDB | utf8mb4 |
| `payment` | 4 | InnoDB | utf8mb4 |
| `orders` | 4 | InnoDB | utf8mb4 |

## Warnings

- None.