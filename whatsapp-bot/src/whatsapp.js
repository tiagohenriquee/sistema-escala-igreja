import makeWASocket, {
  useMultiFileAuthState,
  DisconnectReason,
  fetchLatestBaileysVersion,
} from "@whiskeysockets/baileys";
import qrcode from "qrcode-terminal";
import pino from "pino";

import { config } from "./config.js";

const logger = pino({ level: "silent" });

let currentSock = null;
let connected = false;

export function getSock() {
  return currentSock;
}

export function isConnected() {
  return connected;
}

/**
 * Abre (ou reabre) a conexão com o WhatsApp.
 * - Na primeira vez, imprime o QR Code no terminal para parear.
 * - A sessão fica salva em config.authDir; reinícios não pedem QR de novo.
 * - Reconecta sozinho, exceto quando a sessão é encerrada pelo celular (logout).
 */
export async function connect() {
  const { state, saveCreds } = await useMultiFileAuthState(config.authDir);
  const { version } = await fetchLatestBaileysVersion();

  const sock = makeWASocket({
    version,
    auth: state,
    logger,
    printQRInTerminal: false,
    browser: ["Escala Mídia", "Chrome", "1.0.0"],
  });
  currentSock = sock;

  sock.ev.on("creds.update", saveCreds);

  sock.ev.on("connection.update", (update) => {
    const { connection, lastDisconnect, qr } = update;

    if (qr) {
      console.log("\n📱 Abra o WhatsApp no celular → Aparelhos conectados → Conectar um aparelho");
      console.log("   e escaneie o QR abaixo:\n");
      qrcode.generate(qr, { small: true });
    }

    if (connection === "open") {
      connected = true;
      console.log("✅ WhatsApp conectado.");
    }

    if (connection === "close") {
      connected = false;
      const statusCode = lastDisconnect?.error?.output?.statusCode;
      const loggedOut = statusCode === DisconnectReason.loggedOut;
      if (loggedOut) {
        console.log(
          "🔴 Sessão encerrada no celular. Apague a pasta de sessão (" +
            config.authDir +
            ") e rode de novo para parear."
        );
      } else {
        console.log(`🔌 Conexão caiu (code=${statusCode}). Reconectando em 3s...`);
        setTimeout(() => connect().catch((e) => console.error("Falha ao reconectar:", e)), 3000);
      }
    }
  });

  return sock;
}

/** Lista os grupos em que a conta participa: [{ id, subject, size }]. */
export async function listGroups(sock) {
  const chats = await sock.groupFetchAllParticipating();
  return Object.values(chats)
    .map((g) => ({ id: g.id, subject: g.subject, size: g.size ?? g.participants?.length }))
    .sort((a, b) => a.subject.localeCompare(b.subject));
}

/** Envia uma mensagem de texto para um JID (grupo ...@g.us ou contato). */
export async function sendText(sock, jid, text) {
  return sock.sendMessage(jid, { text });
}
