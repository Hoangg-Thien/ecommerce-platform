import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import process from 'node:process'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '^/ai/chat$': {
        target: process.env.AI_CHAT_PROXY_TARGET || 'http://127.0.0.1:8100',
        configure(proxy) {
          proxy.on('proxyReq', request => {
            request.removeHeader('X-Service-Token');
            if (process.env.AI_SERVICE_TOKEN) request.setHeader('X-Service-Token', process.env.AI_SERVICE_TOKEN);
          });
        },
      },
    },
  },
})
