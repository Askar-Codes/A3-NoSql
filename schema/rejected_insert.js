// Show what happens when an invalid order is inserted.
// Run: mongosh "$MONGODB_URI" schema/rejected_insert.js
// The order has quantity 2.5, so it breaks multipleOf: 1.

const badOrder = {
  attendeeId: ObjectId("00000000000000000000003d"),
  event: {
    eventId: ObjectId("00000000000000000000000b"),
    title: "Astana Jazz Night",
    startsAt: new Date("2027-01-31T01:00:52.092Z"),
    venueName: "Astana Music Hall",
    venueCity: "Astana"
  },
  ticketTierId: "standard",
  ticketTierName: "Standard",
  unitPriceKzt: 17108,
  quantity: 2.5,
  totalPriceKzt: 42770,
  status: "paid",
  purchasedAt: new Date(),
  tickets: [
    { ticketCode: "REJX-0001-0001" },
    { ticketCode: "REJX-0001-0002" }
  ]
};

try {
  db.orders.insertOne(badOrder);
  print("Unexpected: the invalid order was accepted.");
} catch (error) {
  print("Error: " + error.message);
  printjson(error.errInfo);
}
