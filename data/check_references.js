// Check references, copied fields, ticket counts and remaining stock.
// Run: node data/check_references.js

const { MongoClient } = require("mongodb");

async function countOrphans(db, from, localField, foreignField) {
  const rows = await db
    .collection(from)
    .aggregate([
      {
        $lookup: {
          from: foreignField.collection,
          localField,
          foreignField: foreignField.field,
          as: "matches"
        }
      },
      { $match: { matches: { $eq: [] } } },
      { $count: "count" }
    ])
    .toArray();
  return rows.length > 0 ? rows[0].count : 0;
}

async function main() {
  const uri = process.env.MONGODB_URI;
  if (!uri) {
    throw new Error("Set MONGODB_URI first (see .env.example).");
  }

  const client = new MongoClient(uri);
  try {
    await client.connect();
    const db = client.db();

    const orphanEvents = await countOrphans(db, "events", "venue.venueId", {
      collection: "venues",
      field: "_id"
    });
    const orphanOrdersByEvent = await countOrphans(db, "orders", "event.eventId", {
      collection: "events",
      field: "_id"
    });
    const orphanOrdersByAttendee = await countOrphans(db, "orders", "attendeeId", {
      collection: "attendees",
      field: "_id"
    });

    const venues = await db.collection("venues").find().toArray();
    const events = await db.collection("events").find().toArray();
    const orders = await db.collection("orders").find().toArray();

    const venueById = new Map(venues.map((venue) => [venue._id.toString(), venue]));
    const eventById = new Map(events.map((event) => [event._id.toString(), event]));

    let capacityProblems = 0;
    let tierIdProblems = 0;
    let titleProblems = 0;
    let eventCopyProblems = 0;
    for (const event of events) {
      const venue = venueById.get(event.venue.venueId.toString());
      const totalTickets = event.ticketTiers.reduce(
        (sum, tier) => sum + tier.totalTicketCount,
        0
      );
      if (!venue || totalTickets > venue.capacity) {
        capacityProblems += 1;
      }

      const titleStartsWithCity = event.title.startsWith(`${event.venue.city} `);
      const titleHasNoDigits = !/[0-9]/.test(event.title);
      if (!titleStartsWithCity || !titleHasNoDigits) {
        titleProblems += 1;
      }

      const tierIds = new Set(event.ticketTiers.map((tier) => tier.tierId));
      if (tierIds.size !== event.ticketTiers.length) {
        tierIdProblems += 1;
      }

      const sameVenueCopy =
        venue &&
        event.venue.name === venue.name &&
        event.venue.city === venue.city;
      if (venue && !sameVenueCopy) {
        eventCopyProblems += 1;
      }
    }

    const paidQuantity = new Map();
    const ticketCodes = new Set();
    let tierAndCodeProblems = 0;
    let orderCopyProblems = 0;
    for (const order of orders) {
      for (const ticket of order.tickets) {
        if (ticketCodes.has(ticket.ticketCode)) {
          tierAndCodeProblems += 1;
        }
        ticketCodes.add(ticket.ticketCode);
      }

      const event = eventById.get(order.event.eventId.toString());
      if (!event) {
        continue;
      }

      const tier = event.ticketTiers.find((item) => item.tierId === order.ticketTierId);
      if (!tier) {
        tierAndCodeProblems += 1;
        continue;
      }

      if (order.status === "paid") {
        const key = `${event._id.toString()}:${tier.tierId}`;
        paidQuantity.set(key, (paidQuantity.get(key) || 0) + order.quantity);
      }

      const sameCopy =
        order.event.title === event.title &&
        order.event.startsAt.getTime() === event.startsAt.getTime() &&
        order.event.venueName === event.venue.name &&
        order.event.venueCity === event.venue.city;
      if (!sameCopy) {
        orderCopyProblems += 1;
      }
    }

    let stockProblems = 0;
    for (const event of events) {
      for (const tier of event.ticketTiers) {
        const key = `${event._id.toString()}:${tier.tierId}`;
        const sold = paidQuantity.get(key) || 0;
        if (tier.remainingTicketCount !== tier.totalTicketCount - sold) {
          stockProblems += 1;
        }
      }
    }

    console.log(`counts: venues=${venues.length}, events=${events.length}, attendees=${await db.collection("attendees").countDocuments()}, orders=${orders.length}`);
    console.log(`orphan event venues: ${orphanEvents}`);
    console.log(`orphan orders by event: ${orphanOrdersByEvent}`);
    console.log(`orphan orders by attendee: ${orphanOrdersByAttendee}`);
    console.log(`capacity problems: ${capacityProblems}`);
    console.log(`duplicate tier ids: ${tierIdProblems}`);
    console.log(`title/city problems: ${titleProblems}`);
    console.log(`tier/code problems: ${tierAndCodeProblems}`);
    console.log(`event copy problems: ${eventCopyProblems}`);
    console.log(`order copy problems: ${orderCopyProblems}`);
    console.log(`remaining stock problems: ${stockProblems}`);

    const totalProblems =
      orphanEvents +
      orphanOrdersByEvent +
      orphanOrdersByAttendee +
      capacityProblems +
      tierIdProblems +
      titleProblems +
      tierAndCodeProblems +
      eventCopyProblems +
      orderCopyProblems +
      stockProblems;
    if (totalProblems > 0) {
      process.exitCode = 1;
    }
  } finally {
    await client.close();
  }
}

main().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
