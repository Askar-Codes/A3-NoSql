// Q07 (operation 6). How can an attendee cancel a paid order and
// return its tickets to the tier?

const orderId = ObjectId("00000000000000000000010e");
const attendeeId = ObjectId("0000000000000000000000d9");

const order = db.orders.findOne({
  _id: orderId,
  attendeeId: attendeeId,
  status: "paid"
});

if (!order) {
  throw new Error("Paid order not found");
}

const cancelled = db.orders.updateOne(
  { _id: orderId, attendeeId: attendeeId, status: "paid" },
  { $set: { status: "cancelled" } }
);

if (cancelled.modifiedCount === 1) {
  try {
    const returned = db.events.updateOne(
      {
        _id: order.event.eventId,
        "ticketTiers.tierId": order.ticketTierId
      },
      { $inc: { "ticketTiers.$.remainingTicketCount": order.quantity } }
    );
    if (returned.modifiedCount !== 1) {
      throw new Error("Event tier not found; tickets were not returned");
    }
  } catch (error) {
    db.orders.updateOne(
      { _id: orderId, attendeeId: attendeeId, status: "cancelled" },
      { $set: { status: "paid" } }
    );
    throw error;
  }
}

printjson({
  orderId: orderId,
  orderModified: cancelled.modifiedCount,
  returnedTickets: order.quantity,
  tier: order.ticketTierId
});
