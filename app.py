import os
import re
import requests

from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# =====================================
# 1. BASIC CONFIGURATION
# =====================================

load_dotenv()

app = Flask(__name__)

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")

live_chat_id = None
next_page_token = None
reading = False
polling_interval = 5000


# =====================================
# 2. HTTP SESSION WITH RETRY
# =====================================

session = requests.Session()

retry_strategy = Retry(
    total=1,
    connect=1,
    read=0,
    backoff_factor=0.2,
    status_forcelist=[500, 502, 503, 504],
    allowed_methods=["GET"]
)

adapter = HTTPAdapter(max_retries=retry_strategy)

session.mount("https://", adapter)


# =====================================
# 3. EXTRACT YOUTUBE VIDEO ID
# =====================================

def extract_video_id(url):

    patterns = [
        r"(?:v=)([a-zA-Z0-9_-]{11})",
        r"youtu\.be/([a-zA-Z0-9_-]{11})",
        r"youtube\.com/live/([a-zA-Z0-9_-]{11})"
    ]

    for pattern in patterns:

        match = re.search(pattern, url)

        if match:
            return match.group(1)

    return None


# =====================================
# 4. HOME PAGE
# =====================================

@app.route("/")
def home():

    return render_template("index.html")


# =====================================
# 5. CONNECT YOUTUBE LIVE
# =====================================

@app.route("/connect", methods=["POST"])
def connect():

    global live_chat_id, next_page_token, reading

    data = request.get_json() or {}

    video_url = data.get("url", "").strip()

    video_id = extract_video_id(video_url)

    if not video_id:

        return jsonify({
            "success": False,
            "message": "Invalid YouTube Live URL"
        })

    if not YOUTUBE_API_KEY:

        return jsonify({
            "success": False,
            "message": "API Key not found in .env"
        })

    try:

        response = session.get(

            "https://www.googleapis.com/youtube/v3/videos",

            params={
                "part": "liveStreamingDetails,snippet",
                "id": video_id,
                "key": YOUTUBE_API_KEY
            },

            timeout=(5, 10)

        )

        result = response.json()

        if response.status_code != 200:

            return jsonify({
                "success": False,
                "message": result.get(
                    "error", {}
                ).get(
                    "message",
                    "YouTube API Error"
                )
            })

        if not result.get("items"):

            return jsonify({
                "success": False,
                "message": "Video not found or not accessible"
            })

        video = result["items"][0]

        live_details = video.get(
            "liveStreamingDetails", {}
        )

        chat_id = live_details.get(
            "activeLiveChatId"
        )

        if not chat_id:

            return jsonify({
                "success": False,
                "message": "Active Live Chat not found"
            })

        live_chat_id = chat_id

        next_page_token = None

        reading = False

        return jsonify({

            "success": True,

            "message": "YouTube Live Connected Successfully!",

            "video_title": video.get(
                "snippet", {}
            ).get(
                "title", "YouTube Live"
            ),

            "live_chat_id": live_chat_id

        })

    except requests.RequestException as error:

        return jsonify({
            "success": False,
            "message": "Connection Error: " + str(error)
        })

    except ValueError:

        return jsonify({
            "success": False,
            "message": "Invalid response from YouTube API"
        })


# =====================================
# 6. START CHAT READING
# =====================================

@app.route("/start-reading", methods=["POST"])
def start_reading():

    global reading, next_page_token

    if not live_chat_id:

        return jsonify({
            "success": False,
            "message": "पहले YouTube Live Connect करें।"
        })

    reading = True

    next_page_token = None

    return jsonify({
        "success": True,
        "message": "Chat reading started"
    })


# =====================================
# 7. STOP CHAT READING
# =====================================

@app.route("/stop-reading", methods=["POST"])
def stop_reading():

    global reading

    reading = False

    return jsonify({
        "success": True,
        "message": "Chat reading stopped"
    })


# =====================================
# 8. READ YOUTUBE LIVE CHAT
# =====================================

@app.route("/read-chat", methods=["GET"])
def read_chat():

    global next_page_token, polling_interval

    if not reading or not live_chat_id:

        return jsonify({
            "success": False,
            "messages": [],
            "message": "Chat reading is not active"
        })

    params = {

        "liveChatId": live_chat_id,

        "part": "snippet,authorDetails",

        "maxResults": 200,

        "key": YOUTUBE_API_KEY

    }

    if next_page_token:

        params["pageToken"] = next_page_token

    try:

        response = session.get(

            "https://www.googleapis.com/youtube/v3/liveChat/messages",

            params=params,

            timeout=(5, 15)

        )

        result = response.json()

        if response.status_code != 200:

            return jsonify({

                "success": False,

                "messages": [],

                "message": result.get(
                    "error", {}
                ).get(
                    "message",
                    "Chat API Error"
                )

            })

        next_page_token = result.get(
            "nextPageToken"
        )

        polling_interval = result.get(
            "pollingIntervalMillis",
            5000
        )

        print(
            "YouTube Polling:",
            polling_interval,
            "ms | Messages:",
            len(result.get("items", []))
        )

        messages = []

        for item in result.get("items", []):

            snippet = item.get(
                "snippet", {}
            )

            author = item.get(
                "authorDetails", {}
            )

            messages.append({

                "text": snippet.get(
                    "displayMessage", ""
                ).strip(),

                "name": author.get(
                    "displayName", "Student"
                ),

                "channel_id": author.get(
                    "channelId", ""
                )

            })

        return jsonify({

            "success": True,

            "messages": messages,

            "polling_interval": polling_interval

        })

    except requests.RequestException as error:

        return jsonify({

            "success": False,

            "messages": [],

            "message": "Chat Connection Error: " + str(error)

        })

    except ValueError:

        return jsonify({

            "success": False,

            "messages": [],

            "message": "Invalid response from YouTube API"

        })


# =====================================
# 9. RUN APPLICATION
# =====================================

if __name__ == "__main__":

    app.run(

        host="127.0.0.1",

        port=5000,

        debug=True,

        use_reloader=False

    )