// Q09 (operation 9). Can we register three new attendees with one insertMany?

const newAttendees = [
  {
    fullName: "New Attendee One",
    email: "midterm.one@example.com",
    phone: "+7 700 000 00 01",
    createdAt: new Date()
  },
  {
    fullName: "New Attendee Two",
    email: "midterm.two@example.com",
    phone: "+7 700 000 00 02",
    createdAt: new Date()
  },
  {
    fullName: "New Attendee Three",
    email: "midterm.three@example.com",
    phone: "+7 700 000 00 03",
    createdAt: new Date()
  }
];

const result = db.attendees.insertMany(newAttendees);

printjson({
  insertedCount: Object.values(result.insertedIds).length,
  ids: Object.values(result.insertedIds)
});
