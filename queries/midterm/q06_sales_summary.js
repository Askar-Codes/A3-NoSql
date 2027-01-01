// Q06 (operation 7). What are the paid order count, sold tickets
// and revenue for one event? Two finds and a simple loop.

const eventId = ObjectId("00000000000000000000000e");

const event = db.events.findOne({ _id: eventId }, { _id: 0, title: 1 });
const paidOrders = db.orders
  .find({ "event.eventId": eventId, status: "paid" })
  .toArray();

let soldTickets = 0;
let revenueKzt = 0;
for (const order of paidOrders) {
  soldTickets += order.quantity;
  revenueKzt += order.totalPriceKzt;
}

printjson({
  event: event.title,
  paidOrders: paidOrders.length,
  soldTickets: soldTickets,
  revenueKzt: revenueKzt
});
