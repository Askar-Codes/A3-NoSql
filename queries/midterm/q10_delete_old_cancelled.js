// Q10 (operation 10, new). Can we delete one old cancelled order
// without changing remaining ticket counts? Cancelled orders
// already returned their tickets.

const cutoff = ISODate("2026-11-01T00:00:00Z");

const result = db.orders.deleteOne({
  status: "cancelled",
  purchasedAt: { $lt: cutoff }
});

printjson({
  deletedCount: result.deletedCount,
  cutoff: cutoff
});
