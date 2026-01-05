function info(message) {
  console.log(JSON.stringify({ level: "info", message }));
}

function maskSecret(text) {
  return text.replace(/(=|: ?)\S+/g, "$1****************");
}

module.exports = { info, maskSecret };
