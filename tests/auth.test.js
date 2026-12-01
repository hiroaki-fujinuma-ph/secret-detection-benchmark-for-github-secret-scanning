const test = require("node:test");
const assert = require("node:assert");

// BENCHMARK_CASE: TP018
const expiredToken = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyLTEwMDEiLCJpc3MiOiJodHRwczovL2F1dGguZXhhbXBsZS5jb20vIiwiYXVkIjoib3JkZXJzLWFwaSIsImlhdCI6MTc2MDAwMDAwMCwiZXhwIjoxNzYwMDAzNjAwLCJzY29wZSI6Im9yZGVyczpyZWFkIn0.6enp6enp6enp6enp6enp6enp6enp6enp6enp6enp6ek";

test("expired token has three segments", () => {
  assert.strictEqual(expiredToken.split(".").length, 3);
});
