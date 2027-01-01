// Q01 (operation 1). Can a customer buy 3 Standard tickets for a
// published event, and what order is created?

const eventId = ObjectId("00000000000000000000000b");
const attendeeId = ObjectId("00000000000000000000003d");
const tierId = "standard";
const quantity = 3;
const codeChars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";

function makeTicketCode() {
  const parts = [];
  for (let part = 0; part < 3; part += 1) {
    let text = "";
    for (let i = 0; i < 4; i += 1) {
      text += codeChars[Math.floor(Math.random() * codeChars.length)];
    }
    parts.push(text);
  }
  return parts.join("-");
}

const event = db.events.findOne({ _id: eventId });
const tier = event.ticketTiers.find((item) => item.tierId === tierId);

const reservation = db.events.updateOne(
  {
    _id: eventId,
    status: "published",
    ticketTiers: {
      $elemMatch: {
        tierId: tierId,
        remainingTicketCount: { $gte: quantity }
      }
    }
  },
  { $inc: { "ticketTiers.$.remainingTicketCount": -quantity } }
);

if (reservation.modifiedCount !== 1) {
  throw new Error("Tickets are not available");
}

const tickets = [];
for (let i = 0; i < quantity; i += 1) {
  tickets.push({ ticketCode: makeTicketCode() });
}

let result;
try {
  result = db.orders.insertOne({
    attendeeId: attendeeId,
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
    quantity: quantity,
    totalPriceKzt: tier.priceKzt * quantity,
    status: "paid",
    purchasedAt: new Date(),
    tickets: tickets
  });
} catch (error) {
  db.events.updateOne(
    { _id: eventId, "ticketTiers.tierId": tierId },
    { $inc: { "ticketTiers.$.remainingTicketCount": quantity } }
  );
  throw error;
}

printjson({
  orderId: result.insertedId,
  event: event.title,
  tier: tier.name,
  quantity: quantity,
  totalPriceKzt: tier.priceKzt * quantity
});
