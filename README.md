# Assignment 3 — Event Ticketing (MongoDB)

A MongoDB data model for an event ticketing service, made for Assignment 3 (Topic 12). It covers venues, events, ticket tiers, attendees, orders and tickets.

## Requirements

- MongoDB server (`mongod`)
- `mongosh`
- MongoDB Database Tools (`mongoimport`)
- Python 3 with PyMuPDF (`pip install pymupdf`)
- Google Chrome or Microsoft Edge (for `report/build_pdf.py`)

## Files

- `A3_Balakhazy_Askar_SE-2532.pdf` — final report.
- `data/samples/` — one sample document per collection: `venues.json`, `events.json`, `attendees.json`, `orders.json`.
- `queries/three_main_operations.js` — three main operations for `mongosh`; prints their results.
- `docs/a3/` — ERD and CRD diagrams as `.drawio` sources and `.png` images.
- `report/` — report source (`report.html`) and PDF build script (`build_pdf.py`).

## Run

Clone the repository and enter its folder:

```bash
git clone https://github.com/Askar-Codes/A3-NoSql.git
cd A3-NoSql
```

Load the sample data:

```bash
mongoimport --drop --db ticketing --collection venues --file data/samples/venues.json
mongoimport --drop --db ticketing --collection events --file data/samples/events.json
mongoimport --drop --db ticketing --collection attendees --file data/samples/attendees.json
mongoimport --drop --db ticketing --collection orders --file data/samples/orders.json
```

Run the queries:

```bash
mongosh ticketing queries/three_main_operations.js
```

Running the queries reserves 3 tickets; re-import the samples to restore the data.

Build the PDF:

```bash
py report/build_pdf.py
```
