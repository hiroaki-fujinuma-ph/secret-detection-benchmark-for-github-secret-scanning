FROM node:22-slim
WORKDIR /app
COPY package.json ./
# BENCHMARK_CASE: TP023
ENV GITHUB_PACKAGES_TOKEN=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
RUN npm config set //npm.pkg.github.com/:_authToken=$GITHUB_PACKAGES_TOKEN && npm install --omit=dev
COPY app ./app
EXPOSE 3000
CMD ["node", "app/server.js"]
