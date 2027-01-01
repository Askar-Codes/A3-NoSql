// Operation 2: list published events in Astana or Almaty for January-April 2027.
// Run: node app/browse_events.js

const { openClient } = require("./db");

async function main() {
  const client = openClient();
  try {
    await client.connect();
    const events = client.db().collection("events");
    const from = new Date("2027-01-01T00:00:00Z");
    const to = new Date("2027-05-01T00:00:00Z");

    const list = await events
      .find(
        {
          $and: [
            { "venue.city": { $in: ["Astana", "Almaty"] } },
            { startsAt: { $gt: from, $lte: to } },
            { $nor: [{ status: "cancelled" }, { status: "finished" }] }
          ]
        },
        {
          projection: {
            _id: 0,
            title: 1,
            startsAt: 1,
            "venue.name": 1,
            "venue.city": 1
          }
        }
      )
      .sort({ startsAt: 1 })
      .limit(10)
      .toArray();

    console.log(`Found ${list.length} events:`);
    console.log(list);
  } finally {
    await client.close();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
