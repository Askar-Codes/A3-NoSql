// Load orders.json into the orders collection with insertMany.
// Run: node data/load_orders.js

const fs = require("fs");
const path = require("path");
const { MongoClient, ObjectId } = require("mongodb");

function fromExtendedJson(value) {
  if (Array.isArray(value)) {
    return value.map(fromExtendedJson);
  }
  if (value && typeof value === "object") {
    if (typeof value.$oid === "string") {
      return new ObjectId(value.$oid);
    }
    if (typeof value.$date === "string") {
      return new Date(value.$date);
    }
    const result = {};
    for (const [key, item] of Object.entries(value)) {
      result[key] = fromExtendedJson(item);
    }
    return result;
  }
  return value;
}

async function main() {
  const uri = process.env.MONGODB_URI;
  if (!uri) {
    throw new Error("Set MONGODB_URI first (see .env.example).");
  }

  const file = path.join(__dirname, "orders.json");
  const text = fs.readFileSync(file, "utf8");
  const orders = JSON.parse(text).map(fromExtendedJson);

  const client = new MongoClient(uri);
  try {
    await client.connect();
    const collection = client.db().collection("orders");
    await collection.deleteMany({});
    const result = await collection.insertMany(orders, { ordered: true });
    console.log(`orders: ${result.insertedCount} documents inserted`);
  } finally {
    await client.close();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
