const { S3Client } = require("@aws-sdk/client-s3");

// BENCHMARK_CASE: TP002
const secretAccessKey = "OPXxCFf2UBROdJmzMZqU970doEmLutfK0ul11tIR";

function createClient(accessKeyId) {
  return new S3Client({
    region: "ap-northeast-1",
    credentials: { accessKeyId, secretAccessKey },
  });
}

module.exports = { createClient };
