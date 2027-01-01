// Create the four collections with validators and indexes.
// Run: mongosh "$MONGODB_URI" schema/create_collections.js
// The script works on an empty database and can be run again.

const venuesValidator = {
  $jsonSchema: {
    bsonType: "object",
    required: ["name", "city", "address", "capacity"],
    properties: {
      _id: { bsonType: "objectId" },
      name: { bsonType: "string", minLength: 1, maxLength: 120 },
      city: { bsonType: "string", minLength: 2, maxLength: 60 },
      address: { bsonType: "string", minLength: 5, maxLength: 200 },
      capacity: {
        bsonType: "number",
        multipleOf: 1,
        minimum: 100,
        maximum: 50000
      }
    }
  }
};

const eventsValidator = {
  $jsonSchema: {
    bsonType: "object",
    required: ["title", "startsAt", "status", "venue", "ticketTiers"],
    properties: {
      _id: { bsonType: "objectId" },
      title: { bsonType: "string", minLength: 3, maxLength: 150 },
      startsAt: { bsonType: "date" },
      status: { enum: ["published", "cancelled", "finished"] },
      venue: {
        bsonType: "object",
        required: ["venueId", "name", "city"],
        properties: {
          venueId: { bsonType: "objectId" },
          name: { bsonType: "string", minLength: 1, maxLength: 120 },
          city: { bsonType: "string", minLength: 2, maxLength: 60 }
        }
      },
      ticketTiers: {
        bsonType: "array",
        minItems: 1,
        maxItems: 8,
        items: {
          bsonType: "object",
          required: [
            "tierId",
            "name",
            "priceKzt",
            "totalTicketCount",
            "remainingTicketCount"
          ],
          properties: {
            tierId: {
              bsonType: "string",
              minLength: 2,
              maxLength: 20,
              pattern: "^[a-z0-9-]+$"
            },
            name: { bsonType: "string", minLength: 2, maxLength: 40 },
            priceKzt: {
              bsonType: "number",
              multipleOf: 1,
              minimum: 0,
              maximum: 10000000
            },
            totalTicketCount: {
              bsonType: "number",
              multipleOf: 1,
              minimum: 1,
              maximum: 50000
            },
            remainingTicketCount: {
              bsonType: "number",
              multipleOf: 1,
              minimum: 0,
              maximum: 50000
            }
          }
        }
      }
    }
  },
  $expr: {
    $and: [
      {
        $allElementsTrue: [
          {
            $map: {
              input: "$ticketTiers",
              as: "tier",
              in: { $lte: ["$$tier.remainingTicketCount", "$$tier.totalTicketCount"] }
            }
          }
        ]
      },
      {
        $eq: [
          { $size: "$ticketTiers" },
          {
            $size: {
              $setUnion: [
                {
                  $map: {
                    input: "$ticketTiers",
                    as: "tier",
                    in: "$$tier.tierId"
                  }
                },
                []
              ]
            }
          }
        ]
      }
    ]
  }
};

const attendeesValidator = {
  $jsonSchema: {
    bsonType: "object",
    required: ["fullName", "email", "phone", "createdAt"],
    properties: {
      _id: { bsonType: "objectId" },
      fullName: { bsonType: "string", minLength: 2, maxLength: 100 },
      email: {
        bsonType: "string",
        minLength: 2,
        maxLength: 254,
        pattern: "^[a-z0-9._%+-]+@[a-z0-9.-]+\\.[a-z]{2,}$"
      },
      phone: {
        bsonType: "string",
        minLength: 8,
        maxLength: 20,
        pattern: "^\\+[0-9 ]{7,19}$"
      },
      createdAt: { bsonType: "date" }
    }
  }
};

const ordersValidator = {
  $jsonSchema: {
    bsonType: "object",
    required: [
      "attendeeId",
      "event",
      "ticketTierId",
      "ticketTierName",
      "unitPriceKzt",
      "quantity",
      "totalPriceKzt",
      "status",
      "purchasedAt",
      "tickets"
    ],
    properties: {
      _id: { bsonType: "objectId" },
      attendeeId: { bsonType: "objectId" },
      event: {
        bsonType: "object",
        required: ["eventId", "title", "startsAt", "venueName", "venueCity"],
        properties: {
          eventId: { bsonType: "objectId" },
          title: { bsonType: "string", minLength: 3, maxLength: 150 },
          startsAt: { bsonType: "date" },
          venueName: { bsonType: "string", minLength: 1, maxLength: 120 },
          venueCity: { bsonType: "string", minLength: 2, maxLength: 60 }
        }
      },
      ticketTierId: { bsonType: "string", minLength: 2, maxLength: 20 },
      ticketTierName: { bsonType: "string", minLength: 2, maxLength: 40 },
      unitPriceKzt: {
        bsonType: "number",
        multipleOf: 1,
        minimum: 0,
        maximum: 10000000
      },
      quantity: {
        bsonType: "number",
        multipleOf: 1,
        minimum: 1,
        maximum: 10
      },
      totalPriceKzt: {
        bsonType: "number",
        multipleOf: 1,
        minimum: 0,
        maximum: 100000000
      },
      status: { enum: ["paid", "cancelled"] },
      purchasedAt: { bsonType: "date" },
      tickets: {
        bsonType: "array",
        minItems: 1,
        maxItems: 10,
        items: {
          bsonType: "object",
          required: ["ticketCode"],
          properties: {
            ticketCode: {
              bsonType: "string",
              pattern: "^[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$"
            }
          }
        }
      }
    }
  },
  $expr: {
    $and: [
      { $eq: [{ $size: "$tickets" }, "$quantity"] },
      {
        $eq: [
          "$totalPriceKzt",
          { $multiply: ["$quantity", "$unitPriceKzt"] }
        ]
      }
    ]
  }
};

function applyCollection(name, validator, indexes) {
  const exists = db.getCollectionInfos({ name }).length > 0;
  if (exists) {
    db.runCommand({
      collMod: name,
      validator,
      validationLevel: "strict",
      validationAction: "error"
    });
    print(`${name}: validator updated`);
  } else {
    db.createCollection(name, {
      validator,
      validationLevel: "strict",
      validationAction: "error"
    });
    print(`${name}: collection created`);
  }
  const collection = db.getCollection(name);
  for (const index of indexes) {
    const options = { name: index.name };
    if (index.unique) {
      options.unique = true;
    }
    collection.createIndex(index.key, options);
  }
}

applyCollection("venues", venuesValidator, [
  { key: { city: 1, name: 1 }, name: "unique_venue_city_name", unique: true }
]);

applyCollection("events", eventsValidator, [
  { key: { "venue.city": 1, status: 1, startsAt: 1 }, name: "browse_events" }
]);

applyCollection("attendees", attendeesValidator, [
  { key: { email: 1 }, name: "unique_attendee_email", unique: true }
]);

applyCollection("orders", ordersValidator, [
  { key: { attendeeId: 1, purchasedAt: -1 }, name: "orders_by_attendee" },
  { key: { "event.eventId": 1, status: 1 }, name: "orders_by_event_status" },
  { key: { "tickets.ticketCode": 1 }, name: "unique_ticket_code", unique: true }
]);

print("Schema ready.");
