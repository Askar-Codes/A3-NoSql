// Q05 (operation 5). Is this ticket code valid and paid?
// Show the matched ticket and its event copy.

const ticketCode = "DVW4-0CPG-Z6CO";

printjson(
  db.orders.findOne(
    {
      "tickets.ticketCode": ticketCode,
      status: "paid"
    },
    {
      _id: 0,
      status: 1,
      quantity: 1,
      "event.title": 1,
      "event.startsAt": 1,
      "event.venueName": 1,
      "tickets.$": 1
    }
  )
);
