// Q04 (operation 4). What does the event page show for one event:
// venue, tiers, prices and remaining tickets?

const eventId = ObjectId("00000000000000000000000e");

printjson(
  db.events.findOne(
    { _id: eventId },
    {
      _id: 0,
      title: 1,
      startsAt: 1,
      status: 1,
      venue: 1,
      ticketTiers: 1
    }
  )
);
