# 🤖 Expense Tracker Bot

Un bot Telegram intelligente per il tracciamento delle spese che utilizza l'AI per la classificazione automatica e Google Sheets per l'archiviazione dei dati.

## 🌟 Caratteristiche

- 🤖 Classificazione automatica delle spese usando AI
- 📊 Integrazione con Google Sheets per il salvataggio dei dati
- ✅ Sistema di feedback per migliorare l'accuratezza
- 📝 Correzione manuale delle categorie
- 🔄 Normalizzazione automatica delle categorie

## 🚀 Setup

1. Clone il repository:
```bash
git clone https://github.com/TeoFil795/expense-tracker-bot.git
cd expense-tracker-bot
```

2. Installa le dipendenze:
```bash
pip install -r requirements.txt
```

3. Configura le variabili d'ambiente:
Crea un file `.env` con:
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
OPENAI_API_KEY=your_openai_api_key
GOOGLE_SHEET_ID=your_sheet_id
GOOGLE_SHEET_TAB=your_sheet_tab_name
```

4. Configura Google Sheets:
- Crea un progetto su Google Cloud Console
- Abilita Google Sheets API
- Crea credenziali di servizio
- Scarica il file `credentials.json`

5. Avvia il bot:
```bash
python main.py
```

## 💬 Uso

1. Avvia il bot su Telegram
2. Invia un messaggio con una spesa (es. "Cena sushi 38.50 da Kyoto")
3. Il bot classificherà automaticamente la spesa
4. Conferma o correggi la classificazione
5. La spesa verrà salvata su Google Sheets

## 📋 Formato del Foglio Google

Il foglio deve avere le seguenti colonne:
- Data
- Descrizione
- Categoria
- Importo
- Merchant
- Confidence

## 🤝 Contribuire

Sei il benvenuto a contribuire al progetto! Puoi:
- Aprire issues per bug o suggerimenti
- Proporre nuove funzionalità
- Inviare pull requests

## 📝 License

MIT License
