def mysql_type_migration_notes(cursor):
    query = """
    CREATE TABLE migration_probe (
      active TINYINT(1) NOT NULL DEFAULT 1,
      status ENUM('new','paid','shipped','cancelled') NOT NULL,
      customer_id INT UNSIGNED NOT NULL
    )
    """
    return cursor.execute(query)


def procedure_body_example(cursor):
    query = """
    DELIMITER //
    CREATE PROCEDURE rewards.recalculate()
    BEGIN
      SELECT NOW();
    END //
    DELIMITER ;
    """
    return cursor.execute(query)
