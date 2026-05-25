// craco.config.js
const path = require("path");
require("dotenv").config();

// Check if we're in development/preview mode (not production build)
// Craco sets NODE_ENV=development for start, NODE_ENV=production for build
const isDevServer = process.env.NODE_ENV !== "production";

// Environment variable overrides
const config = {
  enableHealthCheck: process.env.ENABLE_HEALTH_CHECK === "true",
  enableVisualEdits: process.env.ENABLE_VISUAL_EDITS === "true" && isDevServer, // Only in dev mode
};

// Conditionally load health check modules only if enabled
let WebpackHealthPlugin;
let setupHealthEndpoints;
let healthPluginInstance;

if (config.enableHealthCheck) {
  WebpackHealthPlugin = require("./plugins/health-check/webpack-health-plugin");
  setupHealthEndpoints = require("./plugins/health-check/health-endpoints");
  healthPluginInstance = new WebpackHealthPlugin();
}

// Conditionally load visual edits plugin only if enabled
let VisualEditsPlugin;
let visualEditsInstance;

if (config.enableVisualEdits) {
  try {
    const VisualEdits = require("@emergentbase/visual-edits/craco");
    VisualEditsPlugin = VisualEdits.default || VisualEdits;
    visualEditsInstance = VisualEditsPlugin({
      // Configure to avoid CDN injection conflicts with custom CSS properties
      injectCDN: false, // Disable CDN injection to prevent Tailwind conflicts
      customCSS: true,  // Use custom CSS instead of CDN
    });
  } catch (error) {
    console.warn("Failed to load visual edits plugin:", error.message);
  }
}

let webpackConfig = {
  eslint: {
    configure: {
      extends: ["plugin:react-hooks/recommended"],
      rules: {
        "react-hooks/rules-of-hooks": "error",
        "react-hooks/exhaustive-deps": "warn",
      },
    },
  },
  webpack: {
    alias: {
      "@": path.resolve(__dirname, "src"),
    },
    configure: (webpackConfig) => {
      // Add ignored patterns to reduce watched directories
      webpackConfig.watchOptions = {
        ...webpackConfig.watchOptions,
        ignored: [
          "**/node_modules/**",
          "**/.git/**",
          "**/build/**",
          "**/dist/**",
          "**/coverage/**",
          "**/public/**",
        ],
      };

      // Add health check plugin to webpack if enabled
      if (config.enableHealthCheck && healthPluginInstance) {
        webpackConfig.plugins.push(healthPluginInstance);
      }

      // Add visual edits plugin to webpack if enabled
      if (config.enableVisualEdits && visualEditsInstance) {
        webpackConfig.plugins.push(visualEditsInstance);
      }

      return webpackConfig;
    },
  },
};

webpackConfig.devServer = (devServerConfig) => {
  // Add health check endpoints if enabled
  if (config.enableHealthCheck && setupHealthEndpoints && healthPluginInstance) {
    const originalSetupMiddlewares = devServerConfig.setupMiddlewares;

    devServerConfig.setupMiddlewares = (middlewares, devServer) => {
      // Call original setup if exists
      if (originalSetupMiddlewares) {
        middlewares = originalSetupMiddlewares(middlewares, devServer);
      }

      // Setup health endpoints
      setupHealthEndpoints(devServer, healthPluginInstance);

      return middlewares;
    };
  }

  return devServerConfig;
};

// NOTE: Visual edits plugin conditionally enabled to avoid Tailwind CDN conflicts
// The @emergentbase/visual-edits/craco plugin is configured with injectCDN: false to prevent
// conflicts with CSS custom properties like hsl(var(--background)) used in this project's theming.
// Set ENABLE_VISUAL_EDITS=true to enable visual editing in development mode.
// The bundled CSS from src/index.css properly processes Tailwind directives with custom properties.

module.exports = webpackConfig;
