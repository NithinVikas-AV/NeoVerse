import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { WebSocketServer } from "ws";
import { spawn } from "child_process";
import fs from "fs";
import path from "path";
import os from "os";

function terminalPlugin() {
  return {
    name: 'terminal-plugin',
    configureServer(server) {
      const wss = new WebSocketServer({ noServer: true })

      server.httpServer.on('upgrade', (request, socket, head) => {
        if (request.url === '/terminal') {
          wss.handleUpgrade(request, socket, head, (ws) => {
            wss.emit('connection', ws, request)
          })
        }
      })

      wss.on('connection', (ws) => {
        let currentProcess = null

        ws.on('message', (message) => {
          try {
            const data = JSON.parse(message.toString())

            if (data.type === 'run') {
              if (currentProcess) {
                currentProcess.kill()
              }

              const ext = data.filename.split('.').pop()
              const tmpFile = path.join(os.tmpdir(), `mini-cursor-temp-${Date.now()}.${ext}`)
              fs.writeFileSync(tmpFile, data.code)

              ws.send(JSON.stringify({ type: 'output', data: `\x1b[90m$ running ${data.filename} via ws...\x1b[0m\r\n` }))

              if (ext === 'py') {
                currentProcess = spawn('python3', ['-u', tmpFile])
              } else if (ext === 'js' || ext === 'jsx') {
                currentProcess = spawn('node', [tmpFile])
              } else {
                ws.send(JSON.stringify({ type: 'output', data: `\x1b[31mUnsupported file type: .${ext}\x1b[0m\r\n` }))
                return
              }

              const sendOutput = (output) => {
                ws.send(JSON.stringify({ type: 'output', data: output.toString() }))
              }

              currentProcess.stdout.on('data', sendOutput)
              currentProcess.stderr.on('data', sendOutput)

              currentProcess.on('close', (code) => {
                ws.send(JSON.stringify({ type: 'output', data: `\x1b[90m\r\n[Process exited with code ${code}]\x1b[0m\r\n` }))
                ws.send(JSON.stringify({ type: 'exit', code }))
                currentProcess = null
                try {
                  fs.unlinkSync(tmpFile)
                } catch (e) { }
              })

              currentProcess.on('error', (err) => {
                ws.send(JSON.stringify({ type: 'output', data: `\x1b[31mFailed to start process: ${err.message}\x1b[0m\r\n` }))
                currentProcess = null
              })
            } else if (data.type === 'input') {
              if (currentProcess && currentProcess.stdin) {
                currentProcess.stdin.write(data.input)
              }
            } else if (data.type === 'kill') {
              if (currentProcess) {
                currentProcess.kill()
                currentProcess = null
              }
            }
          } catch (e) {
            console.error('Error handling terminal message:', e)
          }
        })

        ws.on('close', () => {
          if (currentProcess) {
            currentProcess.kill()
            currentProcess = null
          }
        })
      })
    }
  }
}

export default defineConfig({
  plugins: [react(), terminalPlugin()],
  server: {
    host: "0.0.0.0",
    port: 5173,
    proxy: {
      // Proxy API calls to the FastAPI backend
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
