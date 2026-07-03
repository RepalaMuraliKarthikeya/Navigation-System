# ==============================================================================
# Enterprise Voice Intelligence Platform - Frontend Dockerfile (Multi-Stage)
# ==============================================================================

# --- Stage 1: Build the React Application ---
FROM node:20-alpine AS build

# Set container working directory
WORKDIR /app

# Copy package dependencies definitions
COPY package*.json ./

# Install npm dependencies
RUN npm install

# Copy frontend source files
COPY . .

# Compile TypeScript and build production-ready optimized bundles (dist/)
RUN npm run build

# --- Stage 2: Serve compiled assets using Nginx ---
FROM nginx:1.25-alpine

# Copy built HTML/JS/CSS assets from the builder stage to Nginx serve folder
COPY --from=build /app/dist /usr/share/nginx/html

# Expose web server port
EXPOSE 80

# Start Nginx in foreground mode
CMD ["nginx", "-g", "daemon off;"]
