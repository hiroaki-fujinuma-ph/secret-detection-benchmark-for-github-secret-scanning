const orders = [];

function listOrders(_req, res) {
  res.json(orders);
}

function createOrder(req, res) {
  const order = { id: orders.length + 1, items: req.body.items || [] };
  orders.push(order);
  res.status(201).json(order);
}

module.exports = { listOrders, createOrder };
