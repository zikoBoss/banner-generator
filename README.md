<div align="center">

# 🖼️ XCT Banner Generator

**Generate a Free Fire profile banner image from just a UID — fast, clean, share-ready.**

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Pillow](https://img.shields.io/badge/Pillow-000000?style=flat-square&logo=python&logoColor=white)
[![Telegram](https://img.shields.io/badge/Telegram-XCT%20Team-26A5E4?style=flat-square&logo=telegram&logoColor=white)](https://t.me/XcT_v_TeaM)

</div>

---

## ✨ What it is

**XCT Banner Generator** is a FastAPI service that builds a Free Fire profile
banner for any player from their UID: it fetches the player's data, avatar and
banner artwork, then composes them with the player's name and stats onto a
polished template and returns a ready-to-share image.

## 🚀 Features

- ⚡ **One request** — UID in, banner image out.
- 🎨 **Real artwork** — avatar and banner images fetched and composited with Pillow.
- 🔤 **Unicode-safe text** — bundled Noto Sans Bold with stroke rendering, so
  player names display cleanly.
- 🔁 **Resilient fetching** — image downloads retry automatically.
- 🌐 **CORS enabled** — call it from any web page or bot.

## ▶️ Run it

```bash
pip install -r requirements.txt
python app.py
# serves on http://localhost:5000
```

## 🔌 Usage

```text
GET /profile?uid=PLAYER_UID&key=YOUR_KEY
```

Returns the generated banner image for that player.

---

<div align="center">

**Built by the XCT team** · [xct.codes](https://xct.codes) · [Telegram](https://t.me/XcT_v_TeaM)

</div>
