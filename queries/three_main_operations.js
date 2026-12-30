// Assignment 3 — Event ticketing
// Three main operations from Step 1. Run in mongosh.

// Same IDs as data/samples/events.json and orders.json.
const eventId = ObjectId("6b0e8c9030abae1fbc7e9165");
const attendeeId = ObjectId("6ae854944e28790982cbfae1");

// Operation 1: reserve 3 Standard tickets for a published sample event.
const reservation = db.events.updateOne(
  {
    _id: eventId,
    status: "published",
    ticketTiers: {
      $elemMatch: {
        tierId: "standard",
        remainingTicketCount: { $gte: 3 }
      }
    }
  },
  { $inc: { "ticketTiers.$.remainingTicketCount": -3 } }
);

if (reservation.modifiedCount !== 1) {
  throw new Error("Tickets are not available");
}
// If modifiedCount is 1, the application then inserts the order (not shown here).
print("Operation 1: reserve 3 Standard tickets");
printjson(reservation);

// Operation 2: browse published events in Astana by date.
print("\nOperation 2: published events in Astana");
const events = db.events
  .find(
    {
      "venue.city": "Astana",
      status: "published",
      startsAt: { $gte: ISODate("2027-01-01T00:00:00Z") }
    },
    {
      _id: 0,
      title: 1,
      startsAt: 1,
      "venue.name": 1,
      "venue.city": 1,
      "ticketTiers.name": 1,
      "ticketTiers.priceKzt": 1,
      "ticketTiers.remainingTicketCount": 1
    }
  )
  .sort({ startsAt: 1 })
  .limit(20);
events.forEach(printjson);

// Operation 3: show one attendee's orders, newest first.
print("\nOperation 3: orders for one attendee");
const orders = db.orders
  .find(
    { attendeeId: attendeeId },
    {
      _id: 0,
      status: 1,
      quantity: 1,
      totalPriceKzt: 1,
      purchasedAt: 1,
      "event.title": 1,
      "event.startsAt": 1,
      "event.venueName": 1,
      "event.venueCity": 1,
      "tickets.ticketCode": 1
    }
  )
  .sort({ purchasedAt: -1 });
orders.forEach(printjson);
