package demo;

import jakarta.persistence.EntityManager;
import jakarta.persistence.Query;

public class CustomerRepository {
    private static final String URL = "jdbc:mysql://localhost:3306/sakila";
    private static final String DIALECT = "org.hibernate.dialect.MySQL8Dialect";

    private final EntityManager entityManager;

    public CustomerRepository(EntityManager entityManager) {
        this.entityManager = entityManager;
    }

    public Query citySearch(String city) {
        return entityManager.createNativeQuery(
            "SELECT JSON_EXTRACT(customer.profile, '$.city') FROM customer ORDER BY customer_id LIMIT 20, 10"
        );
    }

    public Query actorRollup() {
        return entityManager.createNativeQuery(
            "SELECT GROUP_CONCAT(actor.name) FROM actor JOIN film_actor fa ON fa.actor_id = actor.actor_id"
        );
    }

    public Query orderProbe() {
        return entityManager.createNativeQuery("SELECT * FROM `orders` WHERE status = ?1");
    }

    public Query tierProcedure() {
        return entityManager.createNativeQuery("CALL rewards.calculate_tier(?1)");
    }
}
