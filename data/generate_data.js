// Generate all sample data with Faker and write Extended JSON files.
// Run: node data/generate_data.js
// The seed is fixed, so every run creates the same data.
// Venue names, cities and event titles are fixed; Faker generates
// attendees, ticket codes, dates and order details.

const fs = require("fs");
const path = require("path");
const { faker } = require("@faker-js/faker");
const { ObjectId } = require("mongodb");

faker.seed(2532);

const OUT_DIR = __dirname;
const EVENT_COUNT = 50;
const ATTENDEE_COUNT = 200;
const ORDER_COUNT = 1000;

const TODAY = new Date("2026-12-31T00:00:00Z");

// Ten fictional venues in real Kazakhstan cities.
const VENUE_TEMPLATES = [
  { name: "Astana Music Hall", city: "Astana", address: "12 Dostyk Street", capacity: 4200 },
  { name: "Astana Congress Arena", city: "Astana", address: "34 Mangilik El Avenue", capacity: 5200 },
  { name: "Almaty Central Concert Hall", city: "Almaty", address: "18 Abylai Khan Avenue", capacity: 3800 },
  { name: "Almaty Event Arena", city: "Almaty", address: "75 Al-Farabi Avenue", capacity: 5600 },
  { name: "Shymkent Drama Theatre", city: "Shymkent", address: "9 Tauke Khan Avenue", capacity: 3200 },
  { name: "Karaganda Concert Palace", city: "Karaganda", address: "21 Bukhar-Zhyrau Avenue", capacity: 3600 },
  { name: "Aktobe Philharmonic Hall", city: "Aktobe", address: "14 Abilkaiyr Khan Street", capacity: 3300 },
  { name: "Atyrau Sports Arena", city: "Atyrau", address: "6 Satpayev Avenue", capacity: 4500 },
  { name: "Aktau Seaside Theatre", city: "Aktau", address: "4 Orken Street", capacity: 3100 },
  { name: "Pavlodar Central Arena", city: "Pavlodar", address: "27 Lomov Street", capacity: 4000 }
];

const EVENT_KINDS = [
  "Jazz Night",
  "Comedy Show",
  "Symphony Concert",
  "Rock Festival",
  "Stand-up Evening",
  "Music Awards",
  "Boxing Night",
  "Ballet Evening",
  "Theatre Premiere",
  "Family Circus Show",
  "Indie Music Night",
  "Dance Show"
];

const CITY_ORDER = [...new Set(VENUE_TEMPLATES.map((venue) => venue.city))];

let idCounter = 0;
function nextId() {
  idCounter += 1;
  return new ObjectId(idCounter.toString(16).padStart(24, "0"));
}

function addDays(date, days) {
  return new Date(date.getTime() + days * 24 * 60 * 60 * 1000);
}

function toExtendedJson(value) {
  if (value instanceof ObjectId) {
    return { $oid: value.toHexString() };
  }
  if (value instanceof Date) {
    return { $date: value.toISOString() };
  }
  if (Array.isArray(value)) {
    return value.map(toExtendedJson);
  }
  if (value && typeof value === "object") {
    const result = {};
    for (const [key, item] of Object.entries(value)) {
      result[key] = toExtendedJson(item);
    }
    return result;
  }
  return value;
}

function writeJson(fileName, documents) {
  const file = path.join(OUT_DIR, fileName);
  fs.writeFileSync(file, JSON.stringify(toExtendedJson(documents), null, 2) + "\n");
  console.log(`${fileName}: ${documents.length} documents`);
}

function makeTicketCode(usedCodes) {
  while (true) {
    const parts = [];
    for (let part = 0; part < 3; part += 1) {
      parts.push(faker.string.alphanumeric({ length: 4, casing: "upper" }));
    }
    const code = parts.join("-");
    if (!usedCodes.has(code)) {
      usedCodes.add(code);
      return code;
    }
  }
}

// Venues
const venues = VENUE_TEMPLATES.map((venue) => ({
  _id: nextId(),
  ...venue
}));

// Events: 5 events per venue. Each city has its own list of kinds, so
// titles are unique and always start with the venue city.
const events = [];
const eventTitles = new Set();
const cityTitleCounts = new Map();
const tierTemplates = [
  { tierId: "standard", name: "Standard", min: 15000, max: 25000 },
  { tierId: "vip", name: "VIP", min: 35000, max: 60000 },
  { tierId: "fan", name: "Fan Zone", min: 8000, max: 14000 },
  { tierId: "balcony", name: "Balcony", min: 6000, max: 12000 }
];

for (let i = 0; i < EVENT_COUNT; i += 1) {
  const venueIndex = i % venues.length;
  const venue = venues[venueIndex];
  const round = Math.floor(i / venues.length);

  const slot = cityTitleCounts.get(venue.city) || 0;
  const cityOffset = CITY_ORDER.indexOf(venue.city);
  const kind = EVENT_KINDS[(slot + cityOffset) % EVENT_KINDS.length];
  const title = `${venue.city} ${kind}`;
  if (eventTitles.has(title)) {
    throw new Error(`Duplicate event title: ${title}`);
  }
  eventTitles.add(title);
  cityTitleCounts.set(venue.city, slot + 1);

  let status;
  let startsAt;
  if (round < 3) {
    status = "published";
    startsAt = faker.date.between({
      from: new Date("2027-01-05T00:00:00Z"),
      to: new Date("2027-05-31T00:00:00Z")
    });
  } else if (round === 3 || venueIndex < 3) {
    status = "finished";
    startsAt = faker.date.between({
      from: new Date("2026-09-01T00:00:00Z"),
      to: new Date("2026-12-20T00:00:00Z")
    });
  } else {
    status = "cancelled";
    startsAt = faker.date.between({
      from: new Date("2026-11-01T00:00:00Z"),
      to: new Date("2027-03-31T00:00:00Z")
    });
  }

  const tierCount = faker.number.int({ min: 2, max: 4 });
  const chosenTiers = tierTemplates.slice(0, tierCount);
  const ticketTiers = chosenTiers.map((template) => {
    const totalTicketCount = faker.number.int({ min: 300, max: 700 });
    return {
      tierId: template.tierId,
      name: template.name,
      priceKzt: faker.number.int({ min: template.min, max: template.max }),
      totalTicketCount,
      remainingTicketCount: totalTicketCount
    };
  });

  events.push({
    _id: nextId(),
    title,
    startsAt,
    status,
    venue: {
      venueId: venue._id,
      name: venue.name,
      city: venue.city
    },
    ticketTiers
  });
}

// Attendees: fictional names, example.com emails and made-up phone numbers.
function cleanLocalPart(text) {
  const cleaned = text
    .toLowerCase()
    .replace(/[^a-z0-9._-]/g, "")
    .replace(/\.{2,}/g, ".")
    .replace(/^[._-]+|[._-]+$/g, "");
  return cleaned.length > 0 ? cleaned : "buyer";
}

const attendees = [];
for (let i = 0; i < ATTENDEE_COUNT; i += 1) {
  const firstName = faker.person.firstName();
  const lastName = faker.person.lastName();
  const localPart = cleanLocalPart(`${firstName}.${lastName}`);
  const phone =
    `+7 7${faker.number.int({ min: 10, max: 99 })} ` +
    `${faker.number.int({ min: 100, max: 999 })} ` +
    `${faker.number.int({ min: 10, max: 99 })} ` +
    `${faker.number.int({ min: 10, max: 99 })}`;
  attendees.push({
    _id: nextId(),
    fullName: `${firstName} ${lastName}`,
    email: `${localPart}.${i}@example.com`,
    phone,
    createdAt: faker.date.between({
      from: new Date("2025-06-01T00:00:00Z"),
      to: new Date("2026-11-30T00:00:00Z")
    })
  });
}

// Event weights: a few popular events, many rare ones and some with no orders.
// Cancelled events have no orders. Finished events keep their past sales.
function eventWeight(event, index) {
  if (event.status === "cancelled") return 0;
  if (event.status === "finished") {
    return index === 40 ? 15 : 2;
  }
  if (index < 10) {
    if (index % 3 === 0) return 15;
    if (index % 3 === 1) return 5;
    return 2;
  }
  if (index < 20) return 2;
  if (index < 25) return 0.8;
  return 0;
}

const weightedEvents = events
  .map((event, index) => ({ weight: eventWeight(event, index), value: event }))
  .filter((item) => item.weight > 0);

const paidQuantity = new Map();
function soldKey(eventId, tierId) {
  return `${eventId.toHexString()}:${tierId}`;
}
function getPaidQuantity(eventId, tierId) {
  return paidQuantity.get(soldKey(eventId, tierId)) || 0;
}

const usedCodes = new Set();
const orders = [];

function pickQuantity() {
  return faker.helpers.weightedArrayElement([
    { weight: 30, value: 1 },
    { weight: 30, value: 2 },
    { weight: 20, value: 3 },
    { weight: 12, value: 4 },
    { weight: 8, value: 5 }
  ]);
}

for (let i = 0; i < ORDER_COUNT; i += 1) {
  let event;
  let tier;
  let quantity;
  let status;
  let purchasedAt;

  while (true) {
    event = faker.helpers.weightedArrayElement(weightedEvents);
    tier = faker.helpers.weightedArrayElement(
      event.ticketTiers.map((item, index) => ({
        weight: index === 0 ? 6 : index === 1 ? 3 : 1,
        value: item
      }))
    );
    quantity = pickQuantity();
    status = faker.number.int({ min: 1, max: 100 }) <= 10 ? "cancelled" : "paid";

    if (status === "paid") {
      const sold = getPaidQuantity(event._id, tier.tierId);
      if (sold + quantity > tier.totalTicketCount) {
        continue;
      }
    }

    const endDate = addDays(event.startsAt, -2) < TODAY
      ? addDays(event.startsAt, -2)
      : TODAY;
    purchasedAt = faker.date.between({
      from: new Date("2026-08-01T00:00:00Z"),
      to: endDate
    });
    break;
  }

  if (status === "paid") {
    const key = soldKey(event._id, tier.tierId);
    paidQuantity.set(key, getPaidQuantity(event._id, tier.tierId) + quantity);
  }

  const attendee = faker.helpers.arrayElement(attendees);
  const tickets = [];
  for (let t = 0; t < quantity; t += 1) {
    tickets.push({ ticketCode: makeTicketCode(usedCodes) });
  }

  orders.push({
    _id: nextId(),
    attendeeId: attendee._id,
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
    quantity,
    totalPriceKzt: tier.priceKzt * quantity,
    status,
    purchasedAt,
    tickets
  });
}

// Remaining stock = total tickets - paid tickets (cancelled orders returned stock).
for (const event of events) {
  for (const tier of event.ticketTiers) {
    const sold = getPaidQuantity(event._id, tier.tierId);
    tier.remainingTicketCount = tier.totalTicketCount - sold;
  }
}

writeJson("venues.json", venues);
writeJson("events.json", events);
writeJson("attendees.json", attendees);
writeJson("orders.json", orders);

console.log(`Generated ${orders.length} orders.`);
