// Operation 1: buy 3 Standard tickets.
// If the order insert fails, the reserved tickets are returned.
// Run: node app/purchase.js

const crypto = require("crypto");
const { openClient } = require("./db");

const TIER_ID = "standard";
const QUANTITY = 3;
const CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";

function makeTicketCode() {
  const parts = [];
  for (let part = 0; part < 3; part += 1) {
    let text = "";
    for (let i = 0; i < 4; i += 1) {
      text += CODE_CHARS[crypto.randomInt(CODE_CHARS.length)];
    }
    parts.push(text);
  }
  return parts.join("-");
}

async function main() {
  const client = openClient();
  try {
    await client.connect();
    const db = client.db();
    const events = db.collection("events");
    const attendees = db.collection("attendees");
    const orders = db.collection("orders");

    const event = await events.findOne(
      {
        status: "published",
        ticketTiers: {
          $elemMatch: {
            tierId: TIER_ID,
            remainingTicketCount: { $gte: QUANTITY }
          }
        }
      },
      { sort: { startsAt: 1 } }
    );
    if (!event) {
      throw new Error("No published event with enough Standard tickets.");
    }

    const attendee = await attendees.findOne({}, { sort: { _id: 1 } });
    if (!attendee) {
      throw new Error("No attendee found.");
    }

    const tier = event.ticketTiers.find((item) => item.tierId === TIER_ID);
    const reservation = await events.updateOne(
      {
        _id: event._id,
        status: "published",
        ticketTiers: {
          $elemMatch: {
            tierId: TIER_ID,
            remainingTicketCount: { $gte: QUANTITY }
          }
        }
      },
      { $inc: { "ticketTiers.$.remainingTicketCount": -QUANTITY } }
    );

    if (reservation.modifiedCount !== 1) {
      throw new Error("Tickets are not available.");
    }

    const order = {
      attendeeId: attendee._id,
      event: {
        eventId: event._id,
        title: event.title,
        startsAt: event.startsAt,
        venueName: event.venue.name,
        venueCity: event.venue.city
      },
      ticketTierId: tier.tierId,
      ticketTierName: tier.name,
      unitPriceKzt: tier.priceKzt,
      quantity: QUANTITY,
      totalPriceKzt: tier.priceKzt * QUANTITY,
      status: "paid",
      purchasedAt: new Date(),
      tickets: Array.from({ length: QUANTITY }, () => ({
        ticketCode: makeTicketCode()
      }))
    };

    try {
      const result = await orders.insertOne(order);
      console.log(`Order created: ${result.insertedId}`);
      console.log(`Event: ${event.title}`);
      console.log(`Total: ${order.totalPriceKzt} KZT for ${QUANTITY} tickets`);
    } catch (error) {
      await events.updateOne(
        { _id: event._id, "ticketTiers.tierId": TIER_ID },
        { $inc: { "ticketTiers.$.remainingTicketCount": QUANTITY } }
      );
      console.log("Order insert failed; tickets returned to the event.");
      throw error;
    }
  } finally {
    await client.close();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
