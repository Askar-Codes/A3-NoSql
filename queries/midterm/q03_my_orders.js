// Q03 (operation 3). Which paid orders of one attendee have a total
// of at least 20,000 KZT? Newest first, at most 10.

const attendeeId = ObjectId("000000000000000000000078");

db.orders
  .find(
    {
      attendeeId: attendeeId,
      status: { $ne: "cancelled" },
      totalPriceKzt: { $not: { $lt: 20000 } }
    },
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
  .sort({ purchasedAt: -1 })
  .limit(10)
  .forEach(printjson);
