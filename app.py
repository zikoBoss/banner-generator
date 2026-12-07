
import io
import os
import asyncio
import unicodedata
import httpx
from fastapi import FastAPI, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

API_KEY = "ziko"

# Back to mahir-info-api (2026-12-07): xAlInAs returns
# "JWT token is temporarily unavailable" and both tools were down.
INFO_API_URL = "https://mahir-info-api.vercel.app/info"

# Keep the existing icon API
ITEM_API_URL = "https://mafu-icon-api.onrender.com/icon?key=MAFU&item_id="

FONT_FILE = "NotoSans-Bold.ttf"

# Unlimited timeout for both Info API and Icon API
client = httpx.AsyncClient(
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=None,
    follow_redirects=True
)

process_pool = ThreadPoolExecutor(max_workers=4)


def load_unicode_font(size):
    try:
        font_path = os.path.join(
            os.path.dirname(__file__),
            FONT_FILE
        )

        if os.path.exists(font_path):
            return ImageFont.truetype(font_path, size)

        return ImageFont.load_default()

    except Exception:
        return ImageFont.load_default()


async def fetch_image_bytes(item_id, retries=3):
    if not item_id or str(item_id) == "0":
        return None

    item_id = str(item_id)
    url = f"{ITEM_API_URL}{item_id}"

    for attempt in range(retries + 1):
        try:
            resp = await client.get(url)

            if resp.status_code == 200:
                return resp.content

            if resp.status_code == 404:
                return None

            print(
                f"Image fetch {resp.status_code} "
                f"({item_id}) attempt {attempt + 1}"
            )

        except Exception as e:
            print(f"Image fetch error ({item_id}): {e}")

        if attempt < retries:
            # The icon API sleeps on Render's free tier and answers 502
            # while waking up: wait longer between attempts.
            await asyncio.sleep(8 * (attempt + 1))

    return None


def clean_display_text(text):
    """Make a player/clan name renderable with the banner font: NFKC folds
    fullwidth characters to ASCII, and characters no font can render
    (private-use Apple logo, Hangul filler, enclosed letters) are dropped
    instead of showing as empty boxes."""
    text = unicodedata.normalize("NFKC", str(text or ""))
    kept = []

    for ch in text:
        o = ord(ch)

        if o < 0x20:
            continue
        if 0xE000 <= o <= 0xF8FF:  # private use (e.g. Apple logo)
            continue
        if o == 0x3164:  # Hangul filler
            continue
        if 0x1100 <= o <= 0x11FF:  # Hangul Jamo (NFKC turns the filler into U+1160)
            continue
        if 0x2460 <= o <= 0x24FF:  # enclosed alphanumerics (e.g. Ⓥ)
            continue

        kept.append(ch)

    return "".join(kept).strip()


def bytes_to_image(img_bytes):
    if img_bytes:
        return Image.open(
            io.BytesIO(img_bytes)
        ).convert("RGBA")

    return Image.new(
        "RGBA",
        (100, 100),
        (0, 0, 0, 0)
    )


def process_banner_image(data, avatar_bytes, banner_bytes):
    avatar_img = bytes_to_image(avatar_bytes)
    banner_img = bytes_to_image(banner_bytes)

    level = str(data.get("AccountLevel", "0"))
    name = data.get("AccountName", "Unknown")
    guild = data.get("GuildName", "")

    TARGET_HEIGHT = 400

    avatar_img = avatar_img.resize(
        (TARGET_HEIGHT, TARGET_HEIGHT),
        Image.LANCZOS
    )

    b_w, b_h = banner_img.size

    if b_w > 50 and b_h > 50:
        banner_img = banner_img.rotate(
            3,
            resample=Image.BICUBIC,
            expand=True
        )

        b_w, b_h = banner_img.size

        crop_top, crop_bottom, crop_sides = 0.23, 0.32, 0.17

        left, top = b_w * crop_sides, b_h * crop_top
        right, bottom = (
            b_w * (1 - crop_sides),
            b_h * (1 - crop_bottom)
        )

        banner_img = banner_img.crop(
            (left, top, right, bottom)
        )

    b_w, b_h = banner_img.size

    if b_h > 0:
        new_banner_w = int(
            TARGET_HEIGHT * (b_w / b_h) * 2.0
        )

        banner_img = banner_img.resize(
            (new_banner_w, TARGET_HEIGHT),
            Image.LANCZOS
        )

    else:
        banner_img = Image.new(
            "RGBA",
            (800, 400),
            (50, 50, 50)
        )

        new_banner_w = 400

    final_w = TARGET_HEIGHT + new_banner_w
    final_h = TARGET_HEIGHT

    combined = Image.new(
        "RGBA",
        (final_w, final_h),
        (0, 0, 0, 0)
    )

    combined.paste(avatar_img, (0, 0))
    combined.paste(banner_img, (TARGET_HEIGHT, 0))

    draw = ImageDraw.Draw(combined)

    font_large = load_unicode_font(125)
    font_small = load_unicode_font(95)
    font_level = load_unicode_font(50)

    text_x = TARGET_HEIGHT + 40
    text_y = 40

    stroke_col, text_col = "black", "white"

    def draw_text_with_stroke(x, y, text, font, size):
        for dx in range(-size, size + 1):
            for dy in range(-size, size + 1):
                draw.text(
                    (x + dx, y + dy),
                    text,
                    font=font,
                    fill=stroke_col
                )

        draw.text(
            (x, y),
            text,
            font=font,
            fill=text_col
        )

    draw_text_with_stroke(
        text_x + 25,
        text_y,
        name,
        font_large,
        4
    )

    draw_text_with_stroke(
        text_x + 25,
        text_y + 200,
        guild,
        font_small,
        3
    )

    level_txt = f"Lvl.{level}"

    try:
        bbox = draw.textbbox(
            (0, 0),
            level_txt,
            font=font_level
        )

        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]

    except Exception:
        text_w, text_h = len(level_txt) * 20, 40

    px, py = 25, 16

    box_x = final_w - (text_w + px * 2)
    box_y = final_h - (text_h + py * 2)

    draw.rectangle(
        [box_x, box_y, final_w, final_h],
        fill="black"
    )

    draw.text(
        (box_x + px, box_y + py - 6),
        level_txt,
        font=font_level,
        fill="white"
    )

    img_io = io.BytesIO()

    combined.save(img_io, "PNG")
    img_io.seek(0)

    return img_io


@app.get("/")
async def home():
    return {
        "message": "⚡ Banner API with API Key",
        "usage": "/profile?key=ziko&uid=YOUR_UID",
        "note": "You must provide valid key 'ziko'"
    }


@app.get("/profile")
async def get_banner(uid: str, key: str):

    if key != API_KEY:
        raise HTTPException(
            status_code=403,
            detail="Invalid or missing API key"
        )

    if not uid:
        raise HTTPException(
            status_code=400,
            detail="UID required"
        )

    try:
        # Fetch player information without timeout
        resp = await client.get(
            INFO_API_URL,
            params={"uid": uid}
        )

        resp.raise_for_status()

        data = resp.json()

        if not isinstance(data, dict):
            raise HTTPException(
                status_code=502,
                detail="Invalid player API response"
            )

        basic_info = data.get("basicInfo") or {}
        clan_info = data.get("clanBasicInfo") or {}

        # Extract player information
        avatar_id = basic_info.get("headPic")
        banner_id = basic_info.get("bannerId")

        banner_data = {
            "AccountLevel": basic_info.get("level") or 0,
            "AccountName": clean_display_text(
                basic_info.get("nickname")
            ) or "Unknown",
            "GuildName": clean_display_text(
                clan_info.get("clanName")
            )
        }

        # Fetch avatar and banner icons without timeout
        avatar_task = fetch_image_bytes(avatar_id)
        banner_task = fetch_image_bytes(banner_id)

        results = await asyncio.gather(
            avatar_task,
            banner_task
        )

        avatar_bytes, banner_bytes = results

        loop = asyncio.get_running_loop()

        img_io = await loop.run_in_executor(
            process_pool,
            process_banner_image,
            banner_data,
            avatar_bytes,
            banner_bytes
        )

        return Response(
            content=img_io.getvalue(),
            media_type="image/png",
            headers={
                "Cache-Control": "public, max-age=300"
            }
        )

    except httpx.RequestError as e:
        raise HTTPException(
            status_code=502,
            detail=f"Info API request failed: {e}"
        )

    except HTTPException:
        raise

    except Exception as e:
        print(f"Error: {e}")

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@app.on_event("shutdown")
async def shutdown_event():
    await client.aclose()
    process_pool.shutdown()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=5000
    )
