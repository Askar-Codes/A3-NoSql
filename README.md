# Event Ticketing (MongoDB) — Assignment 3 and Midterm

A MongoDB database for an event ticketing service (Topic 12): venues, events, ticket tiers, attendees, orders and embedded tickets. The repository contains the Assignment 3 materials and the Midterm working database.

## Requirements

- Git (tested with 2.55.0)
- MongoDB Community Server 8.x or newer (`mongod`; tested with 9.0.8)
- `mongosh` (tested with 2.14.3)
- MongoDB Database Tools (`mongoimport`, tested with 100.20.1)
- Node.js 18+ with npm (tested with Node 24.20.0 and npm 11.19.0)
- Python 3 with PyMuPDF, Pillow, python-pptx and Google Chrome or Microsoft Edge (only to rebuild the reports and slides)

## Files

- `schema/create_collections.js` — creates the four collections with validators and indexes; it can be run again on an empty or existing database.
- `schema/rejected_insert.js` — inserts one invalid order and prints the validation error.
- `data/generate_data.js` — Faker data generator with a fixed seed; `data/venues.json`, `data/events.json`, `data/attendees.json`, `data/orders.json` — generated Extended JSON data.
- `data/load_orders.js` — loads `orders` with `insertMany`; `data/check_references.js` — checks references with `$lookup`, copied fields, tier ids, ticket codes and remaining stock.
- `data/samples/` — one sample document per collection from Assignment 3.
- `queries/midterm/q01_buy_tickets.js` … `q10_delete_old_cancelled.js` — ten Midterm queries; `q11_sync_event_title.js` — extra check for copied event titles.
- `queries/three_main_operations.js` — Assignment 3 sample queries for `mongosh`.
- `app/db.js` — shared MongoDB connection helper; `app/browse_events.js` — read script; `app/purchase.js` — write script with rollback.
- `docs/a3/` — ERD and CRD from Assignment 3; `docs/midterm/` — Midterm report, slides, UML diagrams and final CRD.
- `A3_Balakhazy_Askar_SE-2532.pdf` — Assignment 3 report; `report/` — its HTML source and build script.
- `report/midterm/build_report.py` and `report/midterm/build_slides.py` — scripts that rebuild the Midterm PDF and PPTX from the screenshots and diagrams in `docs/midterm/`.

## Run the Midterm database

Clone the repository and enter its folder:

```bash
git clone https://github.com/Askar-Codes/A3-NoSql.git
cd A3-NoSql
npm install
```

Set the connection string to an empty local database. The scripts read `MONGODB_URI` from the environment; `.env.example` shows the format and `.env` is ignored by Git:

```bash
export MONGODB_URI="mongodb://127.0.0.1:27017/ticketing_midterm"
```

In Windows PowerShell use:

```powershell
$env:MONGODB_URI = "mongodb://127.0.0.1:27017/ticketing_midterm"
```

Generate the data, create the collections with validators and load the data:

```bash
node data/generate_data.js
mongosh "$MONGODB_URI" schema/create_collections.js
mongoimport --uri "$MONGODB_URI" --collection venues --file data/venues.json --jsonArray
mongoimport --uri "$MONGODB_URI" --collection events --file data/events.json --jsonArray
mongoimport --uri "$MONGODB_URI" --collection attendees --file data/attendees.json --jsonArray
node data/load_orders.js
node data/check_references.js
```

The generator writes Extended JSON (`$oid` and `$date`) with a fixed seed, so every run produces the same data. Venues are fictional venues in real Kazakhstan cities, every event title starts with the venue city and has no random numbers, and attendee names, emails (`example.com`) and phones are fictional. `schema/create_collections.js` creates the four collections, their validators and indexes before the import. `mongoimport` loads `venues`, `events` and `attendees`; `data/load_orders.js` loads `orders` with `insertMany`. The check script must print zero problems.

Show a rejected insert (the order has `quantity: 2.5`, which breaks `multipleOf: 1`):

```bash
mongosh "$MONGODB_URI" schema/rejected_insert.js
```

Run the Midterm queries one by one:

```bash
mongosh "$MONGODB_URI" queries/midterm/q01_buy_tickets.js
mongosh "$MONGODB_URI" queries/midterm/q02_browse_events.js
mongosh "$MONGODB_URI" queries/midterm/q03_my_orders.js
mongosh "$MONGODB_URI" queries/midterm/q04_event_page.js
mongosh "$MONGODB_URI" queries/midterm/q05_check_ticket.js
mongosh "$MONGODB_URI" queries/midterm/q06_sales_summary.js
mongosh "$MONGODB_URI" queries/midterm/q07_cancel_order.js
mongosh "$MONGODB_URI" queries/midterm/q08_publish_event.js
mongosh "$MONGODB_URI" queries/midterm/q09_register_attendees.js
mongosh "$MONGODB_URI" queries/midterm/q10_delete_old_cancelled.js
mongosh "$MONGODB_URI" queries/midterm/q11_sync_event_title.js
```

Queries 01, 07, 08, 09, 10 and 11 change data. Query 10 is a new workload operation (delete one old cancelled order). Query 11 is an extra consistency check for the copied event title.

Run the Node.js scripts:

```bash
node app/browse_events.js
node app/purchase.js
```

`app/purchase.js` reserves 3 tickets with `$inc`, inserts the order and returns the 3 tickets with `$inc` if the order insert fails.

To restore the original sample data after running the queries, drop the database and repeat the generation, schema, import and check commands:

```bash
mongosh "$MONGODB_URI" --eval "db.dropDatabase()"
node data/generate_data.js
mongosh "$MONGODB_URI" schema/create_collections.js
mongoimport --uri "$MONGODB_URI" --collection venues --file data/venues.json --jsonArray
mongoimport --uri "$MONGODB_URI" --collection events --file data/events.json --jsonArray
mongoimport --uri "$MONGODB_URI" --collection attendees --file data/attendees.json --jsonArray
node data/load_orders.js
node data/check_references.js
```

## Assignment 3 sample

The Assignment 3 sample uses a separate database named `ticketing`:

```bash
mongoimport --drop --db ticketing --collection venues --file data/samples/venues.json
mongoimport --drop --db ticketing --collection events --file data/samples/events.json
mongoimport --drop --db ticketing --collection attendees --file data/samples/attendees.json
mongoimport --drop --db ticketing --collection orders --file data/samples/orders.json
mongosh ticketing queries/three_main_operations.js
```

Running the Assignment 3 queries reserves 3 tickets; re-import the samples to restore the data.

Rebuild the Assignment 3 PDF (optional):

```bash
py report/build_pdf.py
```

Rebuild the Midterm PDF and slides (optional; needs the Python packages and Chrome or Edge):

```bash
py report/midterm/build_report.py
py report/midterm/build_slides.py
```
