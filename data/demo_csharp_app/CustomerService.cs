using Microsoft.EntityFrameworkCore;

namespace Demo;

public class CustomerService
{
    private readonly AppDbContext _db;
    private const string ConnectionString = "Server=localhost;Database=sakila;Uid=user;Pwd=password;";

    public CustomerService(AppDbContext db)
    {
        _db = db;
    }

    public void Configure(DbContextOptionsBuilder options)
    {
        options.UseMySql(ConnectionString, ServerVersion.AutoDetect(ConnectionString));
    }

    public IQueryable<Customer> CitySearch()
    {
        return _db.Customers.FromSqlRaw("SELECT JSON_EXTRACT(customer.profile, '$.city') FROM customer LIMIT 20, 10");
    }

    public void Rollup()
    {
        _db.Database.ExecuteSqlRaw("SELECT GROUP_CONCAT(name) FROM actor");
        _db.Database.ExecuteSqlRaw("SELECT * FROM `orders` WHERE status = 'paid'");
        _db.Database.ExecuteSqlRaw("CALL rewards.calculate_tier({0})", 42);
    }
}
