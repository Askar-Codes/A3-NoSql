// Q08 (operation 8). Can an organizer publish a new event
// for an existing venue after checking that the venue is free
// at this start time?

const venueId = ObjectId("000000000000000000000001");
const title = "Astana Summer Jazz Night";
const startsAt = ISODate("2027-06-15T19:00:00Z");

const venue = db.venues.findOne({ _id: venueId });
if (!venue) {
  throw new Error("Venue not found");
}

const conflict = db.events.findOne({
  $or: [
    { title: title, startsAt: startsAt },
    { "venue.venueId": venueId, startsAt: startsAt }
  ]
});
if (conflict) {
  throw new Error("An event already uses this venue at this start time");
}

if (startsAt.getTime() <= Date.now()) {
  throw new Error("A published event must start in the future");
}

const result = db.events.insertOne({
  title: title,
  startsAt: startsAt,
  status: "published",
  venue: {
    venueId: venue._id,
    name: venue.name,
    city: venue.city
  },
  ticketTiers: [
    {
      tierId: "standard",
      name: "Standard",
      priceKzt: 20000,
      totalTicketCount: 400,
      remainingTicketCount: 400
    },
    {
      tierId: "vip",
      name: "VIP",
      priceKzt: 45000,
      totalTicketCount: 100,
      remainingTicketCount: 100
    }
  ]
});

printjson({
  eventId: result.insertedId,
  title: title,
  venue: venue.name
});
