FROM node:18-alpine

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm install

COPY . .

EXPOSE 5173

# Expose Vite dev server to network
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
