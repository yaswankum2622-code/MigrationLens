import { PrismaClient } from "@prisma/client";
import { Sequelize } from "sequelize";

const prisma = new PrismaClient();
const sequelize = new Sequelize("sakila", "user", "password", {
  host: "localhost",
  dialect: "mysql",
});

export async function citySearch(city: string) {
  return prisma.$queryRaw`SELECT JSON_EXTRACT(customer.profile, '$.city') FROM customer LIMIT 20, 10`;
}

export async function actorRollup() {
  return sequelize.query("SELECT GROUP_CONCAT(name) FROM actor");
}

export async function orderSearch(status: string) {
  return Sequelize.literal("SELECT * FROM `orders` WHERE status = 'paid'");
}

export async function procedureCall(customerId: number) {
  return sequelize.query("CALL rewards.calculate_tier(?)", { replacements: [customerId] });
}
