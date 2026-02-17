import websocket, json, sys, threading, os
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime

# CONFIGURAÇÃO DE ACESSO
TOKEN = "HkIdE3RBprBW3IQ"

# --- SERVIDOR PARA O RENDER NÃO DAR ERRO ---
class SimpleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot esta rodando!")

def run_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(('0.0.0.0', port), SimpleHandler)
    server.serve_forever()

# --- LÓGICA DO ROBÔ ---
class BotEliteFree:
    def __init__(self):
        self.precos, self.fechamentos, self.velas = [], [], []
        self.lucro, self.wins, self.losses = 0.0, 0, 0
        self.nivel_soros = 0
        self.stake_inicial = 10.0
        self.proxima_stake = self.stake_inicial
        self.stop_win = 10000.0
        self.stop_loss = 1000.0

    def log(self, msg):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)

    def resultado(self, profit):
        self.lucro += profit
        if profit > 0:
            self.wins += 1
            if self.nivel_soros < 4:
                self.nivel_soros += 1
                self.proxima_stake += profit
            else:
                self.log("🏆 SOROS 4 COMPLETO! Resetando..."); self.nivel_soros = 0; self.proxima_stake = self.stake_inicial
        else:
            self.losses += 1; self.nivel_soros = 0; self.proxima_stake = self.stake_inicial
        
        self.log(f"💰 Saldo: ${self.lucro:.2f} | Soros: {self.nivel_soros}/4")
        if self.lucro >= self.stop_win or self.lucro <= -self.stop_loss:
            self.log("🏁 META ATINGIDA."); sys.exit()

    def on_message(self, ws, msg):
        d = json.loads(msg)
        if "authorize" in d: ws.send(json.dumps({"ticks": "R_100", "subscribe": 1}))
        if "proposal_open_contract" in d:
            c = d['proposal_open_contract']
            if c['is_sold']: self.resultado(float(c['profit']))
        if "tick" in d:
            self.precos.append(d['tick']['quote'])
            if len(self.precos) >= 60:
                cor = "VERDE" if self.precos[-1] > self.precos[0] else "VERMELHA"
                self.fechamentos.append(self.precos[-1])
                self.velas.append(cor)
                if len(self.velas) > 3: self.velas.pop(0)
                if len(self.fechamentos) >= 5 and len(self.velas) == 3:
                    ma = sum(self.fechamentos[-5:]) / 5
                    tendencia = "ALTA" if self.fechamentos[-1] > ma else "QUEDA"
                    moria = "VERDE" if self.velas.count("VERDE") > self.velas.count("VERMELHA") else "VERMELHA"
                    if moria == cor == "VERDE" and tendencia == "ALTA": self.compra(ws, "CALL")
                    elif moria == cor == "VERMELHA" and tendencia == "QUEDA": self.compra(ws, "PUT")
                self.precos = []

    def compra(self, ws, tipo):
        ws.send(json.dumps({"buy": 1, "price": 5000, "parameters": {"amount": round(self.proxima_stake, 2), "basis": "stake", "contract_type": tipo, "currency": "USD", "duration": 1, "duration_unit": "m", "symbol": "R_100"}}))
        self.log(f"🎯 ENTRADA {tipo}: ${self.proxima_stake:.2f}")

def rodar_bot():
    bot = BotEliteFree()
    ws = websocket.WebSocketApp("wss://ws.binaryws.com/websockets/v3?app_id=1089", 
                                on_open=lambda ws: ws.send(json.dumps({"authorize": TOKEN})),
                                on_message=bot.on_message)
    ws.run_forever()

if __name__ == "__main__":
    # Inicia o servidor e o bot em threads separadas
    threading.Thread(target=run_server, daemon=True).start()
    rodar_bot()