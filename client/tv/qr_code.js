import os from "os";
import path from "path";
import { fileURLToPath } from "url";
import QRCode from "qrcode";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

function getLocalIP() {
  const interfaces = os.networkInterfaces();
  for (const name of Object.keys(interfaces)) {
    for (const iface of interfaces[name]) {
      if (iface.family === "IPv4" && !iface.internal) {
        return iface.address;
      }
    }
  }
  return "127.0.0.1";
}

function getLocalPort() {
  return 8001;
}

function createQRCode() {
    // path
    const localIP = getLocalIP();
    const port = getLocalPort();
    const playerURL = `http://${localIP}:${port}`;

    // create qr code
    const outputPath = path.join(__dirname, "assets", "game-qr.png");
    QRCode.toFile(outputPath, playerURL, function (err) {
        if (err) throw err;
        console.log("QR code saved as game-qr.png");
    });
}

export { createQRCode };