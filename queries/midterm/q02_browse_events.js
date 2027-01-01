// Q02 (operation 2). Which published events in Astana or Almaty
// happen in January-April 2027? Soonest first, at most 10.

const from = new Date("2027-01-01T00:00:00Z");
const to = new Date("2027-05-01T00:00:00Z");

db.events
  .find(
    {
      $and: [
        { "venue.city": { $in: ["Astana", "Almaty"] } },
        { startsAt: { $gt: from, $lte: to } },
        { $nor: [{ status: "cancelled" }, { status: "finished" }] }
      ]
    },
    {
      _id: 0,
      title: 1,
      startsAt: 1,
      "venue.name": 1,
      "venue.city": 1,
      "ticketTiers.name": 1,
      "ticketTiers.remainingTicketCount": 1
    }
  )
  .sort({ startsAt: 1 })
  .limit(10)
  .forEach(printjson);
