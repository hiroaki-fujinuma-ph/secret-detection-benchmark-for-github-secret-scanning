const express = require("express");
const { listOrders, createOrder } = require("./handlers/orders");
const logger = require("./lib/logger");

const app = express();
app.use(express.json());
app.get("/healthz", (_req, res) => res.json({ status: "ok" }));
app.get("/orders", listOrders);
app.post("/orders", createOrder);

const port = Number(process.env.PORT || 3000);
app.listen(port, () => logger.info(`orders-service listening on ${port}`));
