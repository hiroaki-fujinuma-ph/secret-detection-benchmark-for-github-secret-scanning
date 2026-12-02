const test = require("node:test");
const assert = require("node:assert");

test("masked credentials never expose the original value", () => {
  // BENCHMARK_CASE: TN014
  const masked = [
    "GITLAB_TOKEN=glpat-********************",
  ];
  masked.forEach((line) => assert.ok(line.includes("****")));
});
