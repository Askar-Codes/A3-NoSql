// Shared connection helper for the Node.js scripts.
// MONGODB_URI is read from the environment (see .env.example).

const { MongoClient } = require("mongodb");

function openClient() {
  const uri = process.env.MONGODB_URI;
  if (!uri) {
    throw new Error("Set MONGODB_URI first (see .env.example).");
  }
  return new MongoClient(uri);
}

module.exports = { openClient };
