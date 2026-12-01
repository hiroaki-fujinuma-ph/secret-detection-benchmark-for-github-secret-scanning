const region = process.env.AWS_REGION || "ap-northeast-1";
// BENCHMARK_CASE: TN002
const secretAccessKey = process.env.AWS_SECRET_ACCESS_KEY;

module.exports = { region, secretAccessKey };
