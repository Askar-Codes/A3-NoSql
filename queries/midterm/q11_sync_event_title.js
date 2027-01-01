// Q11 (extra for operation 8, copy consistency). How do we rename
// an event and update the copied event title in all its orders?

const eventId = ObjectId("00000000000000000000000c");
const newTitle = "Astana Comedy Show: Special Edition";

const eventResult = db.events.updateOne(
  { _id: eventId },
  { $set: { title: newTitle } }
);

const ordersResult = db.orders.updateMany(
  { "event.eventId": eventId },
  { $set: { "event.title": newTitle } }
);

printjson({
  eventModified: eventResult.modifiedCount,
  ordersModified: ordersResult.modifiedCount,
  newTitle: newTitle
});
