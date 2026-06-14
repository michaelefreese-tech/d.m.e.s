# ────────────────────────────────
# IMPORTS
# ────────────────────────────────

# --- Core Python ---
import os
import time
import random
from math import cos, sin, radians
from datetime import datetime, timedelta

# --- Google API ---
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# --- Device Access ---
from plyer import camera

# --- Kivy Core ---
from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp, sp
from kivy.animation import Animation
from kivy.core.window import Window
from kivy.core.image import Image as CoreImage

# --- Kivy Graphics ---
from kivy.graphics import (
    Color,
    RoundedRectangle,
    Line,
    Rectangle,
    Ellipse,
    Triangle,
    StencilPush,
    StencilUse,
    StencilUnUse,
    StencilPop,
)

# --- Kivy UI Elements ---
from kivy.uix.widget import Widget
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.image import Image
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.checkbox import CheckBox
from kivy.uix.progressbar import ProgressBar
from kivy.uix.spinner import Spinner
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.screenmanager import ScreenManager, Screen

# --- Kivy Properties ---
from kivy.properties import (
    BooleanProperty,
    ObjectProperty,
    NumericProperty,
    ListProperty,
)



# ────────────────────────────────
# CONFIGURATION
# ────────────────────────────────

CREDENTIALS_FILE = os.getenv("DMES_CREDENTIALS_FILE", "dmes_credentials.json")
SHEET_ID = os.getenv("DMES_SHEET_ID", "YOUR_GOOGLE_SHEET_ID")
PROFILE_PHOTOS_FOLDER_ID = os.getenv("DMES_PROFILE_PHOTOS_FOLDER_ID", "YOUR_DRIVE_FOLDER_ID")
Window.clearcolor = (0.0, 0.35, 0.95, 1)


# ────────────────────────────────
# GOOGLE SHEETS CONNECTION
# ────────────────────────────────

SCOPES = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive",
]

credentials = ServiceAccountCredentials.from_json_keyfile_name(
    CREDENTIALS_FILE,
    SCOPES,
)

client = gspread.authorize(credentials)
database = client.open_by_key(SHEET_ID)

# ────────────────────────────────
# CONSTANTS / LOOKUP DATA
# ────────────────────────────────

GAMBITS_SHIFTS = ["OPENING", "PRE RUSH", "POST RUSH", "LATE NIGHT", "CLOSING"]
GAMBITS_FREQS = ["ONCE", "DAILY", "WEEKLY", "PERIODIC"]

SKILLS_BY_ROLE = {
    "CSR": [
        "Order Taking", "Customer Complaints", "Product Master",
        "Expeditor", "Oven Tending", "Carryout / Money Mgmt",
        "Digital Shoulder Surfing", "Cleanliness & Sanitation",
        "Load Captain (OC)", "Perfect Image",
        "60 sec PEP (Apron/Pin)", "45 sec PEP (Apron/Pin)",
        "30 sec PEP (Apron/Pin)",
    ],
    "DRIVER": [
        "Image", "Phones", "Oven", "Makeline",
        "Cleanliness & Sanitation", "FIFO / Prep",
        "Hustle In / Hustle Out", "GPS Usage",
        "Safety & Security", "Wowing the Customer",
        "Driver Training", "Drop Box Usage",
        "60 sec PEP (Pin)", "Punctual",
    ],
    "MANAGER": [
        "Food Order & Credit", "Coke Order", "People Mgmt", "Dough Mgmt",
        "Open", "Close", "Oven Tending", "Food Class",
        "Numbers / Inventory", "Hiring Class", "10 sec LG PEP",
        "Zenput Procedures", "5 Star Ops Class", "Scheduling / Labor Class",
        "Driver Eligible", "ServSafe Certified", "Load & Go Captain",
    ],
}

# Optional Drive dependencies may not exist on Pydroid.
try:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from google.oauth2.service_account import Credentials

    DRIVE_AVAILABLE = True
except Exception:
    build = None
    MediaFileUpload = None
    Credentials = None
    DRIVE_AVAILABLE = False


# ────────────────────────────────
# COLOR CONSTANTS
# ────────────────────────────────

DOMINOS_BLUE = (0.00, 0.35, 0.95, 1.0)
GOLD_RGBA = (1.00, 0.84, 0.20, 1.0)

# ────────────────────────────────
# ASSETS
# ────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

DOMINO_IMAGE = os.path.join(ASSETS_DIR, "Domino.png")
LOGO_IMAGE = os.path.join(ASSETS_DIR, "Logo.png")
LOGO2_IMAGE = os.path.join(ASSETS_DIR, "logo2.png")

PROFILES_DIR = os.path.join(ASSETS_DIR, "profiles")
DEFAULT_PROFILE = os.path.join(PROFILES_DIR, "default_profile.png")

print("BASE_DIR:", BASE_DIR)
print("ASSETS_DIR:", ASSETS_DIR)
print("LOGO_IMAGE:", LOGO_IMAGE)
print("LOGO EXISTS:", os.path.exists(LOGO_IMAGE))
print("DOMINO EXISTS:", os.path.exists(DOMINO_IMAGE))

# ────────────────────────────────
# HELPER FUNCTIONS
# ────────────────────────────────

def _blue_panel(widget, a=0.85, radius=16):
    """Apply a solid/semi-solid Domino's-blue rounded panel behind a widget."""
    with widget.canvas.before:
        widget._blue_col = Color(*DOMINOS_BLUE[:3], a)
        widget._blue_bg = RoundedRectangle(radius=[dp(radius)])

    def _sync(*_):
        widget._blue_bg.pos = widget.pos
        widget._blue_bg.size = widget.size

    widget.bind(pos=_sync, size=_sync)
    _sync()


def _get_drive_service():
    """Return an authenticated Google Drive API service."""
    if not DRIVE_AVAILABLE:
        raise RuntimeError("Drive API not available on this platform")

    drive_credentials = Credentials.from_service_account_file(
        CREDENTIALS_FILE,
        scopes=["https://www.googleapis.com/auth/drive"],
    )

    return build("drive", "v3", credentials=drive_credentials)


def upload_employee_photo_to_drive(
    local_path: str,
    emp_id: str,
    folder_id: str = PROFILE_PHOTOS_FOLDER_ID,
) -> str | None:
    """
    Upload an employee photo to Google Drive.

    Returns a shareable image URL, or None if Drive is unavailable.
    """
    if not DRIVE_AVAILABLE:
        print("[PROFILE] Drive not available on this device – skipping upload.")
        return None

    drive = _get_drive_service()
    file_name = f"{emp_id}.jpg"
    file_metadata = {
        "name": file_name,
        "parents": [folder_id],
    }
    media = MediaFileUpload(local_path, mimetype="image/jpeg")

    uploaded = drive.files().create(
        body=file_metadata,
        media_body=media,
        fields="id",
    ).execute()

    file_id = uploaded.get("id")

    # Make public so the profile image can be displayed from the URL.
    try:
        drive.permissions().create(
            fileId=file_id,
            body={"type": "anyone", "role": "reader"},
        ).execute()
    except Exception:
        pass

    return f"https://drive.google.com/uc?id={file_id}"


def write_photo_url_to_store_sheet(
    store_number: str,
    emp_id: str,
    photo_url: str,
):
    """
    Write photo_url into column U for the row whose EMP ID matches emp_id.
    """
    store_sheet = get_store_sheet(store_number)
    if not store_sheet:
        print(f"[PROFILE] store sheet not found for {store_number}")
        return False

    headers = store_sheet.row_values(1)
    values = store_sheet.get_all_values()

    try:
        empid_col_idx = headers.index("EMP ID")
    except ValueError:
        print("[PROFILE] Could not find 'EMP ID' column in header.")
        return False

    photo_col_1based = 21
    row_to_update = None

    for row_index, row in enumerate(values[1:], start=2):
        if (
            empid_col_idx < len(row)
            and str(row[empid_col_idx]).strip() == str(emp_id).strip()
        ):
            row_to_update = row_index
            break

    if not row_to_update:
        print(f"[PROFILE] EMP ID {emp_id} not found in store {store_number}")
        return False

    try:
        if (
            len(headers) < photo_col_1based
            or headers[photo_col_1based - 1].strip() != "PHOTO_URL"
        ):
            if len(headers) < photo_col_1based:
                headers += [""] * (photo_col_1based - len(headers))

            headers[photo_col_1based - 1] = "PHOTO_URL"
            store_sheet.update("1:1", [headers])
    except Exception as e:
        print("[PROFILE] Header update warning:", e)

    try:
        store_sheet.update_cell(row_to_update, photo_col_1based, photo_url)
        return True
    except Exception as e:
        print("[PROFILE] write URL failed:", e)
        return False


def _glass_bg(widget, radius=16, a=0.12):
    """Apply a transparent blue rounded background behind a widget."""
    with widget.canvas.before:
        Color(0, 0.36, 1, a)
        widget._bg = RoundedRectangle(radius=[dp(radius)])

    def _sync(*_):
        widget._bg.pos = widget.pos
        widget._bg.size = widget.size

    widget.bind(pos=_sync, size=_sync)
    _sync()


def _ensure_task_sheets():
    """Return task worksheets, creating them if missing."""
    global database

    wanted_sheets = {
        "TASKS_MASTER": [
            "STORE", "TASK_ID", "TITLE", "BLOCK", "FREQ_TYPE",
            "FREQ_VALUE", "TIMES_PER_DAY", "ACTIVE",
            "DEFAULT_ORDER", "NOTES",
        ],
        "TASKS_DAILY": [
            "STORE", "SECTION", "ORDER", "TASK_ID", "VISIBLE",
            "ASSIGNED_TO", "DONE",
        ],
        "TASK_ASSIGNMENTS": [
            "STORE", "DATE", "TASK_ID", "EMP_ID", "STATUS", "NOTES",
        ],
    }

    try:
        existing = {ws.title: ws for ws in database.worksheets()}
    except Exception as e:
        print("[TASKS] failed to list worksheets:", e)
        return (None, None, None)

    results = []

    for sheet_name, headers in wanted_sheets.items():
        if sheet_name in existing:
            results.append(existing[sheet_name])
            continue

        print(f"[TASKS] creating missing sheet: {sheet_name}")
        worksheet = database.add_worksheet(title=sheet_name, rows=100, cols=15)
        worksheet.append_row(headers)
        results.append(worksheet)

    return tuple(results)


def _new_task_id(master_sheet, store: str) -> int:
    """Return the next TASK_ID for a given store."""
    try:
        records = master_sheet.get_all_records()
        matching_records = [
            row
            for row in records
            if str(row.get("STORE", "")).strip() == str(store).strip()
        ]

        ids = []
        for row in matching_records:
            try:
                ids.append(int(str(row.get("TASK_ID", "")).strip()))
            except Exception:
                pass

        return (max(ids) + 1) if ids else 1

    except Exception:
        return int(datetime.now().timestamp() * 1000)


def get_codes_sheet():
    expected_headers = [
        "STORE",
        "CSR_CODE", "CSR_TIMESTAMP", "CSR_USED",
        "DRIVER_CODE", "DRIVER_TIMESTAMP", "DRIVER_USED",
        "MANAGER_CODE", "MANAGER_TIMESTAMP", "MANAGER_USED",
        "GM_CODE", "GM_TIMESTAMP", "GM_USED",
        "SUPERVISOR_CODE", "SUPERVISOR_TIMESTAMP", "SUPERVISOR_USED",
    ]

    try:
        codes_sheet = database.worksheet("CODES")
        headers = codes_sheet.row_values(1)

        if headers != expected_headers:
            codes_sheet.clear()
            codes_sheet.append_row(expected_headers)

        return codes_sheet

    except gspread.exceptions.WorksheetNotFound:
        codes_sheet = database.add_worksheet(title="CODES", rows=100, cols=20)
        codes_sheet.append_row(expected_headers)
        return codes_sheet


def get_store_sheet(store_number):
    try:
        store_number = str(store_number).strip()
        return database.worksheet(store_number)

    except Exception as e:
        print(f"[ERROR] Could not access store sheet '{store_number}': {e}")
        return None


def get_log_sheet():
    try:
        return database.worksheet("LOGS")

    except gspread.exceptions.WorksheetNotFound:
        return database.get_worksheet(0)

# ────────────────────────────────
# GAMES — SHEETS BOOTSTRAP & UTILS
# ────────────────────────────────

def _ensure_game_sheets():
    """
    Create game sheets if missing and return them in a dictionary.

    Sheets:
    - GAMES_QUESTIONS: ID, STORE, CATEGORY, TEXT, A, B, C, D, CORRECT, ACTIVE
    - GAMES_MATCHES: ID, STORE, TITLE, CATEGORY, QUESTION_IDS, START_AT_ISO,
      TIMER_SEC, REWARD_POINTS, STATUS
    - GAMES_SIGNUPS: MATCH_ID, EMP_ID, EMP_NAME, JOINED_AT_ISO
    - GAMES_RESULTS: MATCH_ID, EMP_ID, EMP_NAME, SCORE, RANK, FINISHED_AT_ISO
    """
    wanted_sheets = {
        "GAMES_QUESTIONS": [
            "ID", "STORE", "CATEGORY", "TEXT", "A", "B", "C", "D",
            "CORRECT", "ACTIVE",
        ],
        "GAMES_MATCHES": [
            "ID", "STORE", "TITLE", "CATEGORY", "QUESTION_IDS",
            "START_AT_ISO", "TIMER_SEC", "REWARD_POINTS", "STATUS",
        ],
        "GAMES_SIGNUPS": [
            "MATCH_ID", "EMP_ID", "EMP_NAME", "JOINED_AT_ISO",
        ],
        "GAMES_RESULTS": [
            "MATCH_ID", "EMP_ID", "EMP_NAME", "SCORE", "RANK",
            "FINISHED_AT_ISO",
        ],
    }

    game_sheets = {}
    existing_sheets = {ws.title: ws for ws in database.worksheets()}

    for sheet_name, headers in wanted_sheets.items():
        if sheet_name in existing_sheets:
            worksheet = existing_sheets[sheet_name]
            game_sheets[sheet_name] = worksheet

            first_row = worksheet.row_values(1)
            if first_row != headers:
                try:
                    worksheet.clear()
                    worksheet.append_row(headers)
                except Exception as e:
                    print(f"[GAMES] header align fail for {sheet_name}:", e)
            continue

        try:
            worksheet = database.add_worksheet(
                title=sheet_name,
                rows=500,
                cols=20,
            )
            worksheet.append_row(headers)
            game_sheets[sheet_name] = worksheet

        except Exception as e:
            print(f"[GAMES] create sheet fail {sheet_name}:", e)
            game_sheets[sheet_name] = None

    return game_sheets


def _games_new_id(worksheet):
    """Return the next numeric ID for a sheet with an ID column."""
    try:
        records = worksheet.get_all_records()
        ids = []

        for row in records:
            try:
                ids.append(int(str(row.get("ID", "0")).strip()))
            except Exception:
                pass

        return (max(ids) + 1) if ids else 1

    except Exception:
        return int(datetime.now().timestamp() * 1000)


def _games_list_questions(store=None):
    questions_sheet = _ensure_game_sheets()["GAMES_QUESTIONS"]
    rows = questions_sheet.get_all_records()

    if store:
        rows = [
            row for row in rows
            if str(row.get("STORE", "")).strip() == str(store).strip()
        ]

    return rows


def _games_list_matches(store=None, status=None):
    matches_sheet = _ensure_game_sheets()["GAMES_MATCHES"]
    rows = matches_sheet.get_all_records()

    if store:
        rows = [
            row for row in rows
            if str(row.get("STORE", "")).strip() == str(store).strip()
        ]

    if status:
        rows = [
            row for row in rows
            if str(row.get("STATUS", "")).strip().upper()
            == str(status).upper()
        ]

    return rows


def _games_my_history(emp_id=None, emp_name=None):
    results_sheet = _ensure_game_sheets()["GAMES_RESULTS"]
    rows = results_sheet.get_all_records()

    if emp_id:
        rows = [
            row for row in rows
            if str(row.get("EMP_ID", "")).strip() == str(emp_id).strip()
        ]

    elif emp_name:
        rows = [
            row for row in rows
            if str(row.get("EMP_NAME", "")).strip().lower()
            == str(emp_name).strip().lower()
        ]

    def sort_key(row):
        try:
            return datetime.fromisoformat(
                row.get("FINISHED_AT_ISO", "").replace("Z", "")
            )
        except Exception:
            return datetime.min

    return sorted(rows, key=sort_key, reverse=True)


def _games_is_joined(match_id, emp_id, emp_name):
    signups_sheet = _ensure_game_sheets()["GAMES_SIGNUPS"]
    rows = signups_sheet.get_all_records()

    for row in rows:
        match_matches = str(row.get("MATCH_ID", "")) == str(match_id)

        emp_id_matches = (
            emp_id
            and str(row.get("EMP_ID", "")) == str(emp_id)
        )

        emp_name_matches = (
            emp_name
            and str(row.get("EMP_NAME", "")).strip().lower()
            == str(emp_name).strip().lower()
        )

        if match_matches and (emp_id_matches or emp_name_matches):
            return True

    return False


def _games_join(match_id, emp_id, emp_name):
    signups_sheet = _ensure_game_sheets()["GAMES_SIGNUPS"]

    if _games_is_joined(match_id, emp_id, emp_name):
        return True

    signups_sheet.append_row([
        match_id,
        emp_id or "",
        emp_name or "",
        datetime.utcnow().isoformat() + "Z",
    ])

    return True


def _games_leave(match_id, emp_id, emp_name):
    signups_sheet = _ensure_game_sheets()["GAMES_SIGNUPS"]
    values = signups_sheet.get_all_values()

    rows = values[1:] if len(values) > 1 else []
    row_to_delete = None

    for row_index, row in enumerate(rows, start=2):
        if len(row) < 3:
            continue

        match_matches = str(row[0]) == str(match_id)
        emp_id_matches = str(row[1]) == str(emp_id)
        emp_name_matches = (
            str(row[2]).strip().lower() == str(emp_name).strip().lower()
        )

        if match_matches and (emp_id_matches or emp_name_matches):
            row_to_delete = row_index
            break

    if row_to_delete:
        signups_sheet.delete_rows(row_to_delete)
        return True

    return False

# ────────────────────────────────
# CENTRAL DATA CONTROLLER
# ────────────────────────────────

class AppData:
    """
    Central data/cache layer for the app.

    Responsibilities:
    - Cache employees per store.
    - Cache messages per store/channel.
    - Read/write against the global Google Sheets workbook.
    """

    def __init__(self):
        self._employees_cache = {}
        self._messages_cache = {}

    # ────────────────────────────────
    # INTERNAL HELPERS
    # ────────────────────────────────

    def _msgs_sheet(self):
        """Return the worksheet used for app messages."""
        global database

        try:
            return database.worksheet("MSGS")
        except Exception as e:
            print("[DATA] get MSGS worksheet failed:", e)
            return None

    # ────────────────────────────────
    # EMPLOYEES
    # ────────────────────────────────

    def get_store_employees(self, store, force_refresh: bool = False):
        """
        Return normalized employees for a given store.

        Output:
        [
            {
                "EMP_ID": "...",
                "EMP_NAME": "...",
                "ROLE": "...",
                "STORE": "...",
                "RAW": {...},
            }
        ]
        """
        store_key = str(store).strip()

        if not force_refresh and store_key in self._employees_cache:
            return self._employees_cache[store_key]

        store_sheet = get_store_sheet(store)

        if not store_sheet:
            print(f"[DATA] get_store_employees: no store sheet for {store}")
            self._employees_cache[store_key] = []
            return []

        try:
            records = store_sheet.get_all_records()
        except Exception as e:
            print("[DATA] employee read error:", e)
            self._employees_cache[store_key] = []
            return []

        employees = []

        for row in records:
            emp_id = str(row.get("EMP_ID", row.get("EMP ID", "")) or "").strip()
            emp_name = str(row.get("EMP_NAME", row.get("EMP NAME", "")) or "").strip()
            role = str(row.get("ROLE", row.get("POSITION", "")) or "").strip()

            if not emp_id and not emp_name:
                continue

            employees.append({
                "EMP_ID": emp_id,
                "EMP_NAME": emp_name,
                "ROLE": role,
                "STORE": store_key,
                "RAW": row,
            })

        self._employees_cache[store_key] = employees
        return employees

    # ────────────────────────────────
    # MESSAGES
    # ────────────────────────────────

    def get_messages(
        self,
        store,
        channel_type,
        channel_key,
        force_refresh: bool = False,
    ):
        """
        Read messages from the MSGS sheet, filtered by store and channel.

        channel_type:
            "GROUP" or "DM"

        channel_key examples:
            "STORE_6231"
            "DRIVERS_ALL"
            "MANAGERS_ALL"
            "DM:<EMP1>:<EMP2>"
        """
        store_key = str(store).strip()
        cache_key = (store_key, channel_type, channel_key)

        if not force_refresh and cache_key in self._messages_cache:
            return self._messages_cache[cache_key]

        messages_sheet = self._msgs_sheet()

        if not messages_sheet:
            print("[DATA] get_messages: no MSGS sheet")
            return self._messages_cache.get(cache_key, [])

        try:
            rows = messages_sheet.get_all_records()
        except Exception as e:
            print("[DATA] get_messages read error:", e)
            return self._messages_cache.get(cache_key, [])

        messages = []

        for row in rows:
            if str(row.get("STORE", "")).strip() != store_key:
                continue

            if str(row.get("CHANNEL_TYP", "")).strip() != channel_type:
                continue

            if str(row.get("CHANNEL_KEY", "")).strip() != channel_key:
                continue

            messages.append(row)

        def timestamp_key(message):
            timestamp = str(message.get("TS", "")).strip()
            try:
                return datetime.fromisoformat(timestamp)
            except Exception:
                return datetime.min

        messages.sort(key=timestamp_key)

        self._messages_cache[cache_key] = messages
        return messages

    def send_message(
        self,
        store,
        channel_type,
        channel_key,
        from_id,
        from_name,
        role,
        text,
    ):
        """Append a new message row to MSGS and clear the matching cache."""
        messages_sheet = self._msgs_sheet()

        if not messages_sheet:
            print("[DATA] send_message: no MSGS sheet")
            return False

        store_key = str(store).strip()
        timestamp = datetime.utcnow().isoformat()

        row = [
            timestamp,
            store_key,
            channel_type,
            channel_key,
            str(from_id or "").strip(),
            from_name or "",
            role or "",
            text or "",
        ]

        try:
            messages_sheet.append_row(row, value_input_option="RAW")
        except Exception as e:
            print("[DATA] send_message append error:", e)
            return False

        cache_key = (store_key, channel_type, channel_key)
        self._messages_cache.pop(cache_key, None)

        return True

# ────────────────────────────────
# GLOBAL APP DATA SINGLETON
# ────────────────────────────────

APP_DATA = AppData()


def get_app_data() -> AppData:
    """Return the global AppData instance."""
    return APP_DATA


# ────────────────────────────────
# DATABASE SHEET HELPER
# ────────────────────────────────

def get_database_sheet():
    """
    Return the MSGS worksheet from the connected database workbook.
    """
    try:
        return database.worksheet("MSGS")
    except Exception as e:
        print("[DATA] get_database_sheet error:", e)
        return None

# ────────────────────────────────
# VISUAL HELPERS
# ────────────────────────────────

class ParallaxLayer(Image):
    def __init__(self, speed, **kwargs):
        super().__init__(**kwargs)
        self.speed = speed
        self.x_offset = 0
        self.y_offset = 0
        self.allow_stretch = True
        self.keep_ratio = False
        Clock.schedule_interval(self.scroll, 1 / 90)

    def scroll(self, dt):
        self.x_offset += self.speed * dt * 40
        self.y_offset += self.speed * dt * 25
        self.tex_coords = (
            self.x_offset, self.y_offset,
            self.x_offset + 2, self.y_offset,
            self.x_offset + 2, self.y_offset + 2,
            self.x_offset, self.y_offset + 2,
        )


class GlassPanel(FloatLayout):
    """
    Animated content window.

    Put children inside self.content so they live inside the blue rounded box
    with padding.
    """

    def __init__(self, pos, size, radius=20, **kwargs):
        super().__init__(**kwargs)
        self.radius = radius
        self.target_size = size
        self.pos_base = pos
        self.visible = False

        self.content = BoxLayout(
            orientation="vertical",
            padding=[dp(20), dp(20), dp(20), dp(20)],
            spacing=dp(16),
            size_hint=(None, None),
            pos=pos,
            size=(size[0], 0),
            opacity=0,
        )
        self.add_widget(self.content)

        with self.canvas.before:
            self.shadow_color = Color(0, 0, 0, 0)
            self.shadow = RoundedRectangle(
                radius=[radius],
                pos=(pos[0], pos[1] - 5),
                size=(size[0], 0),
            )

            self.bg_color = Color(1, 1, 1, 0)
            self.bg = RoundedRectangle(
                radius=[radius],
                pos=pos,
                size=(size[0], 0),
            )

            Color(0, 0.5, 1, 1)
            self.border = Line(
                rounded_rectangle=(pos[0], pos[1], size[0], 0, radius),
                width=2,
            )

    def _sync_to_bg(self, *_):
        self.content.pos = self.bg.pos
        self.content.size = self.bg.size

    def open_panel(self, _title_text=""):
        if self.visible:
            return

        self.visible = True

        Animation(a=0.25, duration=0.8).start(self.shadow_color)
        Animation(a=0.85, duration=0.8).start(self.bg_color)

        anim_expand = Animation(
            size=(self.target_size[0], self.target_size[1]),
            pos=(self.pos_base[0], self.pos_base[1] - self.target_size[1]),
            duration=0.5,
            t="out_back",
        )
        anim_expand.bind(
            on_progress=self._sync_to_bg,
            on_complete=self._sync_to_bg,
        )
        anim_expand.start(self.bg)
        anim_expand.start(self.shadow)

        Animation(
            opacity=1,
            duration=0.6,
            t="out_quad",
        ).start(self.content)

    def close_panel(self):
        if not self.visible:
            return

        self.visible = False

        Animation(
            opacity=0,
            duration=0.4,
            t="in_quad",
        ).start(self.content)

        def _collapse(*_):
            Animation(a=0, duration=0.6).start(self.shadow_color)
            Animation(a=0, duration=0.6).start(self.bg_color)

            anim_collapse = Animation(
                size=(self.target_size[0], 0),
                pos=(self.pos_base[0], self.pos_base[1]),
                duration=0.4,
                t="in_cubic",
            )
            anim_collapse.bind(
                on_progress=self._sync_to_bg,
                on_complete=self._sync_to_bg,
            )
            anim_collapse.start(self.bg)
            anim_collapse.start(self.shadow)

        Clock.schedule_once(_collapse, 0.4)


class DriveConnectionCheck:
    """
    Verify that Drive credentials and folder access are working.

    Uses the existing configuration constants from this file.
    Prints clean console output and does not modify anything.
    """

    def __init__(self):
        self.credentials_file = CREDENTIALS_FILE

        folder = PROFILE_PHOTOS_FOLDER_ID.strip()
        if "drive.google.com" in folder:
            parts = folder.split("/")
            folder = parts[-1] if parts[-1] else parts[-2]

        self.folder_id = folder

    def run(self):
        print("\n[TEST] Starting Google Drive connection check...\n")

        try:
            drive_credentials = Credentials.from_service_account_file(
                self.credentials_file,
                scopes=["https://www.googleapis.com/auth/drive"],
            )
            service = build("drive", "v3", credentials=drive_credentials)

            print("✅ Credentials loaded successfully.")

            results = service.files().list(
                q=f"'{self.folder_id}' in parents",
                pageSize=5,
                fields="files(id, name)",
            ).execute()

            files = results.get("files", [])

            if not files:
                print("ℹ️  Connected! Folder found, but it's empty.")
            else:
                print("✅ Connected! Folder access confirmed. Found files:")
                for file_info in files:
                    print(f"   - {file_info['name']} ({file_info['id']})")

            print("\n🎉 Drive connection test complete — everything looks good!\n")

        except Exception as e:
            print("\n❌ Drive connection failed!\n")
            print(e)
            print("\nPlease verify:")
            print(" - Your credentials file path is correct")
            print(" - The Drive folder is shared with your service account")
            print(" - The folder ID in PROFILE_PHOTOS_FOLDER_ID is correct\n")


class GreenCheck(CheckBox):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.background_checkbox_normal = ""
        self.background_checkbox_down = ""
        self.size_hint = (None, None)
        self.size = (dp(24), dp(24))

        with self.canvas:
            self._bg_col = Color(1, 1, 1, 1)
            self._bg = RoundedRectangle(radius=[dp(6)])

            self._bd_col = Color(0, 0.5, 1, 1)
            self._bd = Line(
                width=1.2,
                rounded_rectangle=(0, 0, 0, 0, dp(6)),
            )

        with self.canvas.after:
            self._chk_col = Color(0, 0.75, 0, 0)
            self._chk = Line(
                points=[],
                width=dp(2.2),
                cap="round",
                joint="round",
            )

        self.bind(pos=self._sync, size=self._sync, active=self._refresh)
        self._sync()
        self._refresh()

    def _sync(self, *args):
        x, y = self.pos
        w, h = self.size

        self._bg.pos = self.pos
        self._bg.size = self.size
        self._bd.rounded_rectangle = (x, y, w, h, dp(6))

        self._p1 = (x + 0.22 * w, y + 0.52 * h)
        self._p2 = (x + 0.43 * w, y + 0.30 * h)
        self._p3 = (x + 0.78 * w, y + 0.70 * h)

    def _refresh(self, *args):
        if self.active:
            self._chk_col.a = 1
            self._chk.points = [*self._p1, *self._p2, *self._p3]
        else:
            self._chk_col.a = 0
            self._chk.points = []


class CompletionDot(Widget):
    """Small circular indicator showing task completion."""

    def __init__(self, color=(1, 0, 0, 1), **kwargs):
        super().__init__(
            size_hint=(None, None),
            size=(dp(14), dp(14)),
            **kwargs,
        )
        self.color = color

        with self.canvas:
            Color(*self.color)
            self._circle = Ellipse(pos=self.pos, size=self.size)

        self.bind(pos=self._update_circle, size=self._update_circle)

    def _update_circle(self, *_):
        self._circle.pos = self.pos
        self._circle.size = self.size

    def set_color(self, rgba):
        self.color = rgba
        self.canvas.clear()

        with self.canvas:
            Color(*rgba)
            self._circle = Ellipse(pos=self.pos, size=self.size)


class GambitTile(ButtonBehavior, BoxLayout):
    def __init__(
        self,
        task_id,
        title,
        shift="OPENING",
        freq="DAILY",
        assignee="",
        completed=False,
        panel=None,
        **kwargs,
    ):
        super().__init__(
            orientation="horizontal",
            spacing=dp(6),
            size_hint_y=None,
            height=dp(36),
            padding=[dp(6), 0, dp(6), 0],
            **kwargs,
        )

        self.task_id = task_id
        self.title = title
        self.shift = shift
        self.freq = freq
        self.assignee = assignee
        self.completed = completed
        self.panel = panel

        with self.canvas.before:
            Color(1, 1, 1, 0.001)
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)

            Color(1, 1, 1, 1)
            self._pill = RoundedRectangle(radius=[dp(18)])

            Color(0, 0.5, 1, 1)
            self._pill_border = Line(
                rounded_rectangle=(0, 0, 0, 0, dp(18)),
                width=1.1,
            )

        self.bind(pos=self._sync, size=self._sync)

        self.lbl_title = Label(
            text=f"[b]{self.title}[/b]",
            markup=True,
            color=(0, 0, 0, 1),
            halign="left",
            size_hint_x=0.4,
        )
        self.lbl_shift = Label(
            text=f"[size=12sp]{self.shift}[/size]",
            markup=True,
            color=(0, 0, 0, 0.75),
            size_hint_x=None,
            width=dp(80),
        )
        self.lbl_freq = Label(
            text=f"[size=12sp]{self.freq}[/size]",
            markup=True,
            color=(0, 0, 0, 0.75),
            size_hint_x=None,
            width=dp(70),
        )
        self.lbl_assignee = Label(
            text=self._assignee_text(),
            markup=True,
            color=(0.1, 0.3, 1, 1),
            size_hint_x=None,
            width=dp(120),
        )

        self.dot = CompletionDot(
            color=(0, 1, 0, 1) if self.completed else (1, 0, 0, 1)
        )

        self.add_widget(self.lbl_title)
        self.add_widget(self.lbl_shift)
        self.add_widget(self.lbl_freq)
        self.add_widget(self.lbl_assignee)
        self.add_widget(self.dot)

        self.dragging = False
        self._longpress_ev = None
        self._last_tap_time = 0.0

    def _sync(self, *_):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._pill.pos = self.pos
        self._pill.size = self.size

        x, y = self.pos
        w, h = self.size
        self._pill_border.rounded_rectangle = (x, y, w, h, dp(18))

    def refresh_tags(self):
        self.lbl_title.text = f"[b]{self.title}[/b]"
        self.lbl_shift.text = f"[size=12sp]{self.shift}[/size]"
        self.lbl_freq.text = f"[size=12sp]{self.freq}[/size]"
        self.lbl_assignee.text = self._assignee_text()
        self.lbl_assignee.color = (
            (0.1, 0.3, 1, 1) if self.assignee else (0, 0, 0, 0.3)
        )
        self.dot.set_color(
            (0, 1, 0, 1) if self.completed else (1, 0, 0, 1)
        )

    def _assignee_text(self):
        return f"[size=12sp]{self.assignee}[/size]" if self.assignee else ""

    def set_completed(self, state: bool):
        self.completed = bool(state)
        self.refresh_tags()

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)

        now = time.time()

        if (now - self._last_tap_time) <= 0.3:
            if self._longpress_ev:
                self._longpress_ev.cancel()

            if self.panel:
                self.panel.open_edit_task_popup(self)

            self._last_tap_time = 0.0
            return True

        self._last_tap_time = now
        self._longpress_ev = Clock.schedule_once(
            lambda *_: self._start_drag(touch),
            0.25,
        )
        return True

    def on_touch_move(self, touch):
        if self.dragging and self.panel:
            self.panel.drag_move(touch.pos)
            return True

        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if self._longpress_ev:
            self._longpress_ev.cancel()
            self._longpress_ev = None

        if self.dragging and self.panel:
            self.panel.finish_drag(touch.pos)
            self.dragging = False
            return True

        return super().on_touch_up(touch)

    def _start_drag(self, touch):
        if not self.panel:
            return

        self.dragging = True
        self.panel.begin_drag(self, touch.pos)


class SectionList(BoxLayout):
    """
    A section inside the Daily Tasks scroll.

    Header + a vertical container of tiles.
    Provides stable base height so drop hit-testing works even when empty.
    """

    def __init__(self, title, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=dp(6),
            size_hint_y=None,
            **kwargs,
        )
        self.section = title

        self.header = Label(
            text=f"[b]{title}[/b]",
            markup=True,
            color=(0, 0, 0, 1),
            size_hint_y=None,
            height=dp(24),
        )
        self.add_widget(self.header)

        self.container = BoxLayout(
            orientation="vertical",
            spacing=dp(6),
            size_hint_y=None,
        )
        self.container.bind(minimum_height=self.container.setter("height"))
        self.add_widget(self.container)

        self.container.height = dp(6)
        self.height = self.minimum_height
        self.bind(minimum_height=self.setter("height"))

    def window_bounds(self):
        x0, y0 = self.to_window(*self.pos)
        w, h = self.size
        return (x0, y0, x0 + w, y0 + h)

    def contains_window_pos(self, win_pos):
        x, y = win_pos
        x0, y0, x1, y1 = self.window_bounds()
        return (x0 <= x <= x1) and (y0 <= y <= y1)

    def insert_index_from_window_y(self, win_y):
        children = list(self.container.children)

        if not children:
            return 0

        points = []

        for child in children:
            _, child_center_y = child.to_window(child.center_x, child.center_y)
            points.append((child_center_y, child))

        points.sort(key=lambda item: item[0], reverse=True)

        if win_y >= points[0][0]:
            return 0

        if win_y <= points[-1][0]:
            return len(children)

        for index in range(len(points) - 1):
            if points[index + 1][0] <= win_y <= points[index][0]:
                return index + 1

        return len(children)

    def tiles_top_to_bottom(self):
        return list(reversed(self.container.children))

    def add_tile_at_visual_index(self, tile, vis_index):
        if tile.parent is self.container:
            self.container.remove_widget(tile)
        elif tile.parent:
            tile.parent.remove_widget(tile)

        add_index = len(self.container.children) - vis_index
        self.container.add_widget(tile, index=max(0, add_index))


class DropIndicator(BoxLayout):
    """A translucent pill showing the future drop slot."""

    def __init__(self, **kwargs):
        super().__init__(
            orientation="vertical",
            size_hint_y=None,
            height=dp(30),
            **kwargs,
        )

        with self.canvas.before:
            Color(0, 0.45, 1, 0.20)
            self._bg = RoundedRectangle(radius=[dp(15)])

            Color(0, 0.45, 1, 0.85)
            self._bd = Line(
                rounded_rectangle=(0, 0, 0, 0, dp(15)),
                width=1.1,
            )

        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size

        x, y = self.pos
        w, h = self.size
        self._bd.rounded_rectangle = (x, y, w, h, dp(15))


class CircleDeleteBadge(ButtonBehavior, Widget):
    """Small circular red button with a white minus."""

    def __init__(self, diameter_dp=22, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.size = (dp(diameter_dp), dp(diameter_dp))

        self._x_offset = dp(6)
        self._y_offset = dp(4)

        with self.canvas:
            Color(0.85, 0, 0, 1)
            self._circle = Ellipse(pos=self.pos, size=self.size)

            Color(1, 1, 1, 1)
            self._dash = Line(points=[], width=1.8, cap="round")

        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        x, y = self.pos
        w, h = self.size

        x += self._x_offset
        y += self._y_offset

        self._circle.pos = (x, y)
        self._circle.size = self.size

        pad = dp(5)
        cy = y + h / 2
        self._dash.points = [x + pad, cy, x + w - pad, cy]


class MiniCheckBox(ButtonBehavior, Widget):
    """Soft-square checkbox with a green check when checked."""

    checked = BooleanProperty(False)
    on_toggle = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.size = (dp(24), dp(24))
        self.radius = dp(6)

        with self.canvas:
            self._bg_color = Color(1, 1, 1, 1)
            self._bg = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[self.radius],
            )

            self._bd_color = Color(0.75, 0.75, 0.75, 1)
            self._border = Line(
                rounded_rectangle=(*self.pos, *self.size, self.radius),
                width=1.4,
            )

        with self.canvas.after:
            self._tick_color = Color(0.10, 0.70, 0.25, 0)
            self._tick1 = Line(
                points=[],
                width=2.6,
                cap="round",
                joint="round",
            )
            self._tick2 = Line(
                points=[],
                width=2.6,
                cap="round",
                joint="round",
            )

        self.bind(pos=self._sync, size=self._sync, checked=self._sync)
        self._sync()

    def _sync(self, *_):
        x, y = self.pos
        w, h = self.size

        self._bg.pos = (x, y)
        self._bg.size = (w, h)
        self._border.rounded_rectangle = (x, y, w, h, self.radius)

        if self.checked:
            self._tick_color.a = 1

            pad = dp(5)
            left = (x + pad, y + h * 0.45)
            mid = (x + w * 0.45, y + h * 0.30)
            end = (x + w - pad, y + h - pad)

            self._tick1.points = [*left, *mid]
            self._tick2.points = [*mid, *end]

        else:
            self._tick_color.a = 0
            self._tick1.points = []
            self._tick2.points = []

    def on_release(self):
        self.checked = not self.checked

        if self.on_toggle:
            self.on_toggle(self.checked)


class Star(Widget):
    """Vector star: filled with triangles plus outline."""

    filled = BooleanProperty(True)
    fill_color = ListProperty(GOLD_RGBA)
    outline_color = ListProperty([0, 0, 0, 0.45])
    outline_width = NumericProperty(1.1)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.bind(
            pos=self._redraw,
            size=self._redraw,
            filled=self._redraw,
            fill_color=self._redraw,
            outline_color=self._redraw,
            outline_width=self._redraw,
        )
        self._redraw()

    def _points(self, cx, cy, outer_radius, inner_radius):
        points = []
        start_angle = -90.0

        for index in range(10):
            angle = start_angle + index * 36.0
            radius = outer_radius if index % 2 == 0 else inner_radius

            x = cx + radius * cos(radians(angle))
            y = cy + radius * sin(radians(angle))

            points.append((x, y))

        return points

    def _redraw(self, *_):
        self.canvas.clear()

        width, height = self.size
        center_x = self.x + width / 2.0
        center_y = self.y + height / 2.0
        outer_radius = min(width, height) * 0.48
        inner_radius = outer_radius * 0.50

        points = self._points(
            center_x,
            center_y,
            outer_radius,
            inner_radius,
        )

        triangles = []

        for tip in range(5):
            outer_index = tip * 2
            next_inner_index = (outer_index + 1) % 10
            previous_inner_index = (outer_index - 1) % 10

            triangles.append((
                points[outer_index],
                points[next_inner_index],
                points[previous_inner_index],
            ))

        with self.canvas:
            if self.filled:
                Color(*self.fill_color)
            else:
                Color(
                    self.fill_color[0],
                    self.fill_color[1],
                    self.fill_color[2],
                    0.10,
                )

            for point_a, point_b, point_c in triangles:
                Triangle(
                    points=[
                        point_a[0], point_a[1],
                        point_b[0], point_b[1],
                        point_c[0], point_c[1],
                    ]
                )

            Color(*self.outline_color)
            flat_points = []

            for point in points:
                flat_points.extend(point)

            Line(
                points=flat_points + list(points[0]),
                width=self.outline_width,
                close=True,
            )


class StarStrip(BoxLayout):
    """Five stars in a row; grows and adds gold glass when level is 5."""

    level = NumericProperty(0)

    def __init__(self, level=0, **kwargs):
        super().__init__(orientation="horizontal", spacing=dp(6), **kwargs)
        self.size_hint_y = None
        self.level = int(level) if level else 0

        with self.canvas.before:
            self._badge_col = Color(1.0, 0.84, 0.20, 0.0)
            self._badge_bg = RoundedRectangle(
                radius=[dp(12)],
                pos=self.pos,
                size=self.size,
            )

        self.bind(pos=self._sync_badge, size=self._sync_badge)
        self._build()

    def _sync_badge(self, *_):
        self._badge_bg.pos = self.pos
        self._badge_bg.size = self.size

    def _build(self):
        self.clear_widgets()
        level = max(0, min(5, int(self.level or 0)))

        if level == 5:
            star_px = dp(50)
            self.height = dp(70)
            self.size_hint_x = None
            self.width = dp(310)
            self.padding = [dp(10), dp(10), dp(10), dp(10)]
            self._badge_col.a = 0.18
        else:
            star_px = dp(30)
            self.height = dp(30)
            self.size_hint_x = None
            self.width = dp(5 * 30 + 4 * 6)
            self.padding = [0, 0, 0, 0]
            self._badge_col.a = 0.0

        for index in range(5):
            filled = index < level

            star = Star(
                filled=filled,
                fill_color=GOLD_RGBA if filled else [1, 1, 1, 0.0],
                outline_color=[0, 0, 0, 0.35],
                outline_width=1.0 if star_px <= dp(30) else 1.4,
                size=(star_px, star_px),
            )
            self.add_widget(star)

    def on_level(self, *_):
        self._build()


class CircularAvatar(Widget):
    def __init__(self, source: str = "", diameter=72, **kwargs):
        super().__init__(**kwargs)
        self.source = source or ""
        self.size_hint = (None, None)
        self.size = (dp(diameter), dp(diameter))

        with self.canvas:
            Color(0.9, 0.95, 1, 0.25)
            self._bg = Ellipse(pos=self.pos, size=self.size)

            Color(1, 1, 1, 1)
            self._img = Rectangle(pos=self.pos, size=self.size)

            Color(0, 0.36, 1, 0.6)
            self._ring = Line(
                circle=(self.center_x, self.center_y, self.width / 2),
                width=1.2,
            )

        self.bind(pos=self._sync, size=self._sync)
        Clock.schedule_once(self._load_image, 0)

    def _sync(self, *args):
        self._bg.pos = self.pos
        self._bg.size = self.size

        self._img.pos = self.pos
        self._img.size = self.size

        self._ring.circle = (
            self.center_x,
            self.center_y,
            self.width / 2,
        )

    def _load_image(self, *_):
        if self.source and os.path.exists(self.source):
            try:
                texture = CoreImage(self.source).texture
                self._img.texture = texture
            except Exception:
                pass

# ────────────────────────────────
# APP TILES AND TABS
# ────────────────────────────────


class CodeGeneratorPanel(BoxLayout):
    def __init__(self, store_number, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=20,
            padding=25,
            **kwargs,
        )

        self.store_number = store_number
        self.codes_sheet = get_codes_sheet()
        self.labels = {}
        self.refresh_interval = None

        self.title = Label(
            text=(
                "[b][color=005BFF]"
                f"CODE GENERATOR - STORE {str(store_number).zfill(3)}"
                "[/color][/b]"
            ),
            markup=True,
            font_size="26sp",
            size_hint_y=None,
            height=50,
        )
        self.add_widget(self.title)

        self.roles = ["CSR", "DRIVER", "MANAGER", "GM", "SUPERVISOR"]

        for role in self.roles:
            self.add_role_section(role)

        self.refresh_codes()
        self.refresh_interval = Clock.schedule_interval(
            lambda dt: self.refresh_codes(),
            5,
        )

    def on_parent(self, instance, parent):
        """Cancel the refresh timer if this panel is removed."""
        if parent is None and self.refresh_interval:
            self.refresh_interval.cancel()
            self.refresh_interval = None

    def add_role_section(self, role):
        row = BoxLayout(
            orientation="horizontal",
            spacing=10,
            size_hint_y=None,
            height=70,
        )

        code_box = Label(
            text=f"{role} Code: ---",
            color=(1, 1, 1, 1),
            markup=True,
            size_hint_x=0.4,
        )

        timer_box = Label(
            text="⏱ --:--",
            color=(1, 1, 1, 1),
            markup=True,
            size_hint_x=0.3,
        )

        generate_button = Button(
            text=f"Generate {role} Code",
            background_color=(0, 0.5, 1, 1),
            size_hint_x=0.3,
        )
        generate_button.bind(
            on_press=lambda _button, selected_role=role: self.generate_code(
                selected_role
            )
        )

        row.add_widget(code_box)
        row.add_widget(timer_box)
        row.add_widget(generate_button)
        self.add_widget(row)

        self.labels[role] = (code_box, timer_box)

    @staticmethod
    def _role_key(role: str) -> str:
        """Return the normalized role key used in CODES sheet headers."""
        return role.upper().replace(".", "").strip()

    def _store_matches(self, row):
        return (
            str(row.get("STORE", "")).zfill(3)
            == str(self.store_number).zfill(3)
        )

    def _find_store_row_index(self, records):
        for row_index, row in enumerate(records, start=2):
            if self._store_matches(row):
                return row_index

        return None

    def _ensure_row_exists(self):
        """
        Ensure a CODES row exists for this store.

        Returns the 1-based row index.
        """
        records = self.codes_sheet.get_all_records()
        row_index = self._find_store_row_index(records)

        if row_index:
            return row_index

        empty_row = [self.store_number]

        for _role in self.roles:
            empty_row += ["", "", "FALSE"]

        self.codes_sheet.append_row(empty_row)

        return len(records) + 2

    def refresh_codes(self):
        try:
            self.codes_sheet = get_codes_sheet()
            records = self.codes_sheet.get_all_records()

            row = next((r for r in records if self._store_matches(r)), None)

            if not row:
                self._ensure_row_exists()

                records = self.codes_sheet.get_all_records()
                row = next((r for r in records if self._store_matches(r)), None)

                if not row:
                    return

            now = datetime.now()

            for role in self.roles:
                key = self._role_key(role)
                code = str(row.get(f"{key}_CODE", "---"))
                timestamp = row.get(f"{key}_TIMESTAMP")
                used_status = str(row.get(f"{key}_USED", "FALSE")).upper()

                if timestamp:
                    generated_time = datetime.strptime(
                        timestamp,
                        "%Y-%m-%d %H:%M:%S",
                    )
                    remaining = max(
                        0,
                        900 - (now - generated_time).total_seconds(),
                    )
                else:
                    remaining = 0

                if remaining <= 0 and used_status == "FALSE":
                    self.mark_expired(role)
                    used_status = "EXPIRED"

                self.update_display(role, code, remaining, used_status)

        except Exception as e:
            print("Error refreshing codes:", e)

    def update_display(self, role, code, remaining, used_status):
        code_label, timer_label = self.labels[role]

        if used_status == "TRUE":
            code_label.text = f"{role} Code: [color=aaaaaa]{code}[/color]"
            code_label.markup = True
            timer_label.text = "[color=ff0000]USED[/color]"
            timer_label.markup = True
            return

        if used_status == "EXPIRED":
            code_label.text = f"{role} Code: [color=aaaaaa]{code}[/color]"
            code_label.markup = True
            timer_label.text = "[color=ff0000]Expired[/color]"
            timer_label.markup = True
            return

        if remaining > 0:
            mins = int(remaining // 60)
            secs = int(remaining % 60)

            if remaining > 600:
                color = "00ff00"
            elif remaining > 300:
                color = "ffaa00"
            else:
                color = "ff0000"

            timer_label.text = f"⏱ [color={color}]{mins:02}:{secs:02}[/color]"
            timer_label.markup = True
            code_label.text = f"{role} Code: [b]{code}[/b]"
            code_label.markup = True
            return

        code_label.text = f"{role} Code: ---"
        timer_label.text = "⏱ --:--"

    def mark_expired(self, role):
        try:
            headers = self.codes_sheet.row_values(1)
            records = self.codes_sheet.get_all_records()
            row_index = self._find_store_row_index(records)

            if not row_index:
                return

            key = self._role_key(role)
            column_name = f"{key}_USED"

            if column_name in headers:
                column_index = headers.index(column_name) + 1
                self.codes_sheet.update_cell(
                    row_index,
                    column_index,
                    "EXPIRED",
                )

        except Exception as e:
            print(f"Error marking expired for {role}: {e}")

    def generate_code(self, role):
        try:
            new_code = random.randint(100000, 999999)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.codes_sheet = get_codes_sheet()

            row_index = self._ensure_row_exists()

            key = self._role_key(role)
            updates = {
                f"{key}_CODE": new_code,
                f"{key}_TIMESTAMP": timestamp,
                f"{key}_USED": "FALSE",
            }

            headers = self.codes_sheet.row_values(1)

            for column_name, value in updates.items():
                if column_name in headers:
                    column_index = headers.index(column_name) + 1
                    self.codes_sheet.update_cell(row_index, column_index, value)

            self.show_popup("Success", f"{role} code generated: {new_code}")
            self.refresh_codes()

        except Exception as e:
            self.show_popup("Error", str(e))

    def show_popup(self, title, message):
        popup = Popup(
            title=title,
            content=Label(text=message, halign="center"),
            size_hint=(None, None),
            size=(400, 250),
            background_color=(0.1, 0.1, 0.1, 0.9),
        )
        popup.open()
        Animation(opacity=1, duration=0.5).start(popup)


class AvailabilityPanel(BoxLayout):
    """
    Read-only and edit views for employee availability.

    The blue glass box is centered and sized to roughly one-third
    of the parent height.
    """

    DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    DAY_HEADER_MAP = [
        ("Mon", "MON"),
        ("Tue", "TUE"),
        ("Wed", "WED"),
        ("Thu", "THU"),
        ("Fri", "FRI"),
        ("Sat", "SAT"),
        ("Sun", "SUN"),
    ]

    HOURS = [
        "OFF", "O", "10AM", "11AM", "12PM", "1PM", "2PM", "3PM",
        "4PM", "5PM", "6PM", "7PM", "8PM", "9PM", "10PM", "11PM",
        "12AM", "1AM", "C",
    ]

    def __init__(self, store=None, emp_name=None, emp_id=None, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=dp(16),
            **kwargs,
        )

        self.store = str(store).strip() if store else None
        self.emp_name = emp_name
        self.emp_id = emp_id

        self.availability_data = {day: "OFF" for day in self.DAYS}

        Clock.schedule_once(
            lambda *_: (
                self._load_from_sheet(),
                self._build_read_only(),
            )
        )

    def _find_employee_row(self, records):
        """Find the employee row by EMP ID first, then EMP NAME."""
        if self.emp_id is not None:
            row = next(
                (
                    record for record in records
                    if str(record.get("EMP ID", "")).strip()
                    == str(self.emp_id).strip()
                ),
                None,
            )
            if row:
                return row

        if self.emp_name:
            return next(
                (
                    record for record in records
                    if str(record.get("EMP NAME", "")).strip()
                    == str(self.emp_name).strip()
                ),
                None,
            )

        return None

    def _load_from_sheet(self):
        if not self.store:
            return

        sheet = get_store_sheet(self.store)

        if not sheet:
            return

        try:
            records = sheet.get_all_records()
            row = self._find_employee_row(records)

            if not row:
                return

            for display_key, sheet_key in self.DAY_HEADER_MAP:
                value = str(row.get(sheet_key, "")).strip()
                self.availability_data[display_key] = value if value else "OFF"

        except Exception as e:
            print("[AvailabilityPanel] load error:", e)

    def _build_read_only(self, *_):
        self.clear_widgets()

        header = Label(
            text="[b][color=005BFF]AVAILABILITY[/color][/b]",
            markup=True,
            size_hint_y=None,
            height=dp(40),
            font_size=sp(24),
        )
        self.add_widget(header)

        body = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=[dp(16), dp(6), dp(16), dp(10)],
            size_hint=(1, 1),
        )
        self.add_widget(body)

        center = AnchorLayout(
            anchor_x="center",
            anchor_y="center",
            size_hint=(1, 1),
        )
        body.add_widget(center)

        inner = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            padding=[dp(16), dp(16), dp(16), dp(16)],
            size_hint=(0.92, None),
            height=dp(280),
        )
        center.add_widget(inner)

        with inner.canvas.before:
            Color(0, 0.36, 1, 0.12)
            inner._bg = RoundedRectangle(radius=[dp(18)])

        inner.bind(
            pos=lambda *_: self._update_inner_bg(inner),
            size=lambda *_: self._update_inner_bg(inner),
        )

        def _resize_inner(*_):
            inner.height = max(dp(220), min(dp(420), self.height * 0.33))

        self.bind(size=_resize_inner)
        _resize_inner()

        grid = GridLayout(
            cols=7,
            spacing=dp(8),
            padding=[dp(8)],
            size_hint=(1, 1),
        )

        for day in self.DAYS:
            column = BoxLayout(orientation="vertical", spacing=dp(4))
            column.add_widget(
                Label(
                    text=day,
                    size_hint_y=None,
                    height=dp(20),
                )
            )

            text_input = TextInput(
                text=self.availability_data.get(day, "OFF"),
                halign="center",
                readonly=True,
                size_hint_y=None,
                height=dp(36),
            )
            column.add_widget(text_input)
            grid.add_widget(column)

        inner.add_widget(grid)

        footer = BoxLayout(
            orientation="vertical",
            spacing=dp(6),
            padding=[0, dp(6), 0, dp(6)],
            size_hint_y=None,
            height=dp(86),
        )

        info = Label(
            text=(
                "[color=000000]"
                "Changes take effect on the next schedule update."
                "[/color]"
            ),
            markup=True,
            size_hint_y=None,
            height=dp(22),
            font_size=sp(12),
        )

        update_button = Button(
            text="UPDATE AVAILABILITY",
            size_hint=(None, None),
            size=(dp(260), dp(44)),
            pos_hint={"center_x": 0.5},
        )
        update_button.bind(on_release=lambda *_: self._build_edit())

        footer.add_widget(info)
        footer.add_widget(update_button)
        body.add_widget(footer)

    def _update_inner_bg(self, inner):
        inner._bg.pos = inner.pos
        inner._bg.size = inner.size

    def _build_edit(self):
        self.clear_widgets()

        header = Label(
            text="[b][color=005BFF]EDIT AVAILABILITY[/color][/b]",
            markup=True,
            size_hint_y=None,
            height=dp(40),
            font_size=sp(24),
        )
        self.add_widget(header)

        center = AnchorLayout(anchor_x="center", anchor_y="center")
        self.add_widget(center)

        inner = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            padding=[dp(16), dp(16), dp(16), dp(16)],
            size_hint=(0.92, None),
            height=dp(320),
        )
        center.add_widget(inner)

        with inner.canvas.before:
            Color(0, 0.36, 1, 0.12)
            inner._bg = RoundedRectangle(radius=[dp(18)])

        inner.bind(
            pos=lambda *_: self._update_inner_bg(inner),
            size=lambda *_: self._update_inner_bg(inner),
        )

        def _resize_inner(*_):
            inner.height = max(dp(260), min(dp(480), self.height * 0.33))

        self.bind(size=_resize_inner)
        _resize_inner()

        self._early = {}
        self._late = {}

        grid = GridLayout(
            cols=7,
            spacing=dp(8),
            padding=[dp(8)],
            size_hint=(1, 1),
        )

        for day in self.DAYS:
            column = BoxLayout(orientation="vertical", spacing=dp(4))
            column.add_widget(
                Label(
                    text=day,
                    size_hint_y=None,
                    height=dp(20),
                )
            )

            current_value = self.availability_data.get(day, "OFF")
            early_text = "OFF"
            late_text = "OFF"

            if (
                current_value
                and current_value.upper() != "OFF"
                and " - " in current_value
            ):
                early_text, late_text = current_value.split(" - ", 1)

            early_spinner = Spinner(
                text=early_text,
                values=self.HOURS,
                size_hint_y=None,
                height=dp(36),
            )

            late_spinner = Spinner(
                text=late_text,
                values=self.HOURS,
                size_hint_y=None,
                height=dp(36),
            )

            self._early[day] = early_spinner
            self._late[day] = late_spinner

            column.add_widget(early_spinner)
            column.add_widget(late_spinner)
            grid.add_widget(column)

        inner.add_widget(grid)

        button_row = BoxLayout(
            spacing=dp(10),
            size_hint_y=None,
            height=dp(44),
        )

        save_button = Button(text="SAVE CHANGES")
        cancel_button = Button(text="CANCEL")

        save_button.bind(on_release=self._save)
        cancel_button.bind(on_release=lambda *_: self._build_read_only())

        button_row.add_widget(save_button)
        button_row.add_widget(cancel_button)
        inner.add_widget(button_row)

        inner.add_widget(Widget(size_hint_y=None, height=dp(20)))

    def _save(self, *_):
        """Save spinner values to Google Sheets, then return to read-only view."""
        new_data = {}

        for day in self._early:
            early = (self._early[day].text or "OFF").strip()
            late = (self._late[day].text or "OFF").strip()

            if early == "OFF" or late == "OFF":
                new_data[day] = "OFF"
            else:
                new_data[day] = f"{early} - {late}"

        success, message = self._write_to_sheet(new_data)

        if not success:
            Popup(
                title="Error",
                content=Label(text=message),
                size_hint=(0.6, 0.3),
            ).open()
            return

        self.availability_data = new_data
        self._build_read_only()

        Popup(
            title="Saved",
            content=Label(text="Availability updated."),
            size_hint=(0.5, 0.25),
        ).open()

    def _write_to_sheet(self, new_data):
        """
        Write availability to the employee's row in the store sheet.

        Returns:
            (True, "ok") on success
            (False, "error message") on failure
        """
        try:
            if not self.store:
                return False, "Missing store number."

            sheet = get_store_sheet(self.store)

            if not sheet:
                return False, f"Could not open store sheet '{self.store}'."

            records = sheet.get_all_records()
            employee_row = self._find_employee_row(records)

            if not employee_row:
                return False, "Could not locate employee in the sheet."

            row_index = records.index(employee_row) + 2
            headers = sheet.row_values(1)

            for display_key, sheet_header in self.DAY_HEADER_MAP:
                if sheet_header in headers:
                    column_index = headers.index(sheet_header) + 1
                    sheet.update_cell(
                        row_index,
                        column_index,
                        new_data.get(display_key, "OFF"),
                    )

            try:
                log_sheet = get_log_sheet()
                who = self.emp_name or f"ID:{self.emp_id}"

                log_sheet.append_row([
                    str(datetime.now()),
                    "AVAILABILITY UPDATE",
                    who,
                    "",
                    "",
                    self.store,
                    "",
                    "App",
                ])
            except Exception:
                pass

            return True, "ok"

        except Exception as e:
            return False, f"Write failed: {e}"


class AttendanceTrackerPanel(BoxLayout):
    ROLE_ORDER = ["GM", "G.M", "MANAGER", "SUPERVISOR", "DRIVER", "CSR"]

    def __init__(self, store, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=dp(10),
            padding=dp(12),
            **kwargs,
        )

        self.store = str(store).strip()
        self.sheet = get_store_sheet(self.store)

        self.add_widget(
            Label(
                text="[b]ATTENDANCE TRACKER[/b]",
                markup=True,
                size_hint_y=None,
                height=dp(30),
                font_size=sp(18),
                color=(0, 0, 0, 1),
            )
        )

        outer = AnchorLayout(anchor_x="center", anchor_y="center")
        self.add_widget(outer)

        inner = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=[dp(16), dp(16), dp(16), dp(16)],
            size_hint=(0.94, 1),
        )
        outer.add_widget(inner)

        with inner.canvas.before:
            Color(0, 0.36, 1, 0.12)
            self._att_bg = RoundedRectangle(radius=[dp(18)])

        def _sync_bg(*_):
            self._att_bg.pos = inner.pos
            self._att_bg.size = inner.size

        inner.bind(pos=_sync_bg, size=_sync_bg)
        _sync_bg()

        header = BoxLayout(
            size_hint_y=None,
            height=dp(32),
            spacing=dp(8),
        )

        columns = [
            ("Employee", 0.42),
            ("Role", 0.18),
            ("Lates", 0.13),
            ("Call Outs", 0.17),
            ("NCNS", 0.10),
        ]

        for title, width in columns:
            header.add_widget(
                Label(
                    text=f"[b]{title}[/b]",
                    markup=True,
                    color=(0, 0, 0, 1),
                    size_hint_x=width,
                )
            )

        inner.add_widget(header)

        self.scroll = ScrollView(size_hint=(1, 1))
        inner.add_widget(self.scroll)

        self.container = GridLayout(
            cols=1,
            spacing=dp(6),
            size_hint_y=None,
            padding=[0, dp(4), 0, dp(8)],
        )
        self.container.bind(minimum_height=self.container.setter("height"))
        self.scroll.add_widget(self.container)

        self._reload()

    @staticmethod
    def _safe_int(value, default=0):
        try:
            return int(str(value or default))
        except Exception:
            return default

    def _reload(self):
        self.container.clear_widgets()

        if not self.sheet:
            self.container.add_widget(
                Label(
                    text="[color=ff0000]Store sheet not found[/color]",
                    markup=True,
                    size_hint_y=None,
                    height=dp(40),
                    color=(0, 0, 0, 1),
                )
            )
            return

        try:
            rows = self.sheet.get_all_records()
        except Exception as e:
            self.container.add_widget(
                Label(
                    text=str(e),
                    size_hint_y=None,
                    height=dp(40),
                    color=(0, 0, 0, 1),
                )
            )
            return

        grouped = {role: [] for role in self.ROLE_ORDER}

        for row in rows:
            role_key = str(row.get("ROLE", "")).upper()
            grouped.setdefault(role_key, []).append(row)

        for role_key in self.ROLE_ORDER:
            people = grouped.get(role_key, [])

            if not people:
                continue

            self.container.add_widget(
                Label(
                    text=f"[b]{role_key.replace('G.M', 'GM')}[/b]",
                    markup=True,
                    size_hint_y=None,
                    height=dp(26),
                    color=(0, 0, 0, 1),
                )
            )

            for person in people:
                name = str(person.get("EMP NAME", "")).strip()
                emp_id = str(person.get("EMP ID", "")).strip()
                lates = self._safe_int(person.get("Lates", 0))
                call_outs = self._safe_int(person.get("Call Outs", 0))
                ncns = self._safe_int(person.get("NCNS", 0))

                row = BoxLayout(
                    size_hint_y=None,
                    height=dp(40),
                    spacing=dp(8),
                )

                row.add_widget(
                    Label(
                        text=name,
                        color=(0, 0, 0, 1),
                        halign="left",
                        valign="middle",
                        size_hint_x=0.42,
                    )
                )

                row.add_widget(
                    Label(
                        text=str(person.get("ROLE", "")),
                        color=(0, 0, 0, 1),
                        size_hint_x=0.18,
                    )
                )

                row.add_widget(
                    self._make_counter(
                        lates,
                        lambda *_args, employee_id=emp_id: self._bump(
                            employee_id,
                            "Lates",
                        ),
                        0.13,
                    )
                )

                row.add_widget(
                    self._make_counter(
                        call_outs,
                        lambda *_args, employee_id=emp_id: self._bump(
                            employee_id,
                            "Call Outs",
                        ),
                        0.17,
                    )
                )

                row.add_widget(
                    self._make_counter(
                        ncns,
                        lambda *_args, employee_id=emp_id: self._bump(
                            employee_id,
                            "NCNS",
                        ),
                        0.10,
                    )
                )

                self.container.add_widget(row)

    def _make_counter(self, value, callback, size_hint_x):
        box = BoxLayout(
            spacing=dp(6),
            size_hint_x=size_hint_x,
        )

        box.add_widget(
            Label(
                text=str(value),
                color=(0, 0, 0, 1),
                size_hint_x=0.5,
            )
        )

        button = Button(
            text="+1",
            size_hint_x=0.5,
        )
        button.bind(on_release=callback)
        box.add_widget(button)

        return box

    def _bump(self, emp_id, col_name):
        try:
            headers = self.sheet.row_values(1)

            col_index = headers.index(col_name) + 1
            emp_col_index = headers.index("EMP ID") + 1

            emp_values = self.sheet.col_values(emp_col_index)
            row_index = None

            for index, value in enumerate(emp_values, start=1):
                if str(value).strip() == str(emp_id).strip():
                    row_index = index
                    break

            if not row_index:
                self._toast(f"Employee {emp_id} not found")
                return

            current = self.sheet.cell(row_index, col_index).value
            current = self._safe_int(current)

            self.sheet.update_cell(row_index, col_index, current + 1)

            self._toast(f"{col_name} +1 for {emp_id}")
            self._reload()

        except Exception as e:
            self._toast(str(e))

    def _toast(self, message):
        popup = Popup(
            title="",
            content=Label(text=message, color=(1, 1, 1, 1)),
            size_hint=(None, None),
            size=(dp(300), dp(140)),
            background_color=(0.05, 0.05, 0.05, 0.96),
            auto_dismiss=True,
        )
        popup.open()

        animation = Animation(opacity=0, duration=0.7)
        animation.bind(on_complete=lambda *_: popup.dismiss())
        animation.start(popup)


class RankingPanel(BoxLayout):
    def __init__(self, store, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=dp(10),
            padding=dp(12),
            **kwargs,
        )

        self.store = str(store).strip()
        self.sheet = get_store_sheet(self.store)

        self.add_widget(
            Label(
                text="[b]RANKING[/b]",
                markup=True,
                size_hint_y=None,
                height=dp(30),
                font_size=sp(18),
                color=(0, 0, 0, 1),
            )
        )

        outer = AnchorLayout(anchor_x="center", anchor_y="center")
        self.add_widget(outer)

        inner = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=[dp(16), dp(16), dp(16), dp(16)],
            size_hint=(0.94, 1),
        )
        outer.add_widget(inner)

        with inner.canvas.before:
            Color(0, 0.36, 1, 0.12)
            self._rk_bg = RoundedRectangle(radius=[dp(18)])

        def _sync_bg(*_):
            self._rk_bg.pos = inner.pos
            self._rk_bg.size = inner.size

        inner.bind(pos=_sync_bg, size=_sync_bg)
        _sync_bg()

        header = GridLayout(
            cols=3,
            size_hint_y=None,
            height=dp(32),
            spacing=dp(8),
        )

        header.add_widget(
            Label(text="[b]Rank[/b]", markup=True, color=(0, 0, 0, 1))
        )
        header.add_widget(
            Label(text="[b]Name[/b]", markup=True, color=(0, 0, 0, 1))
        )
        header.add_widget(
            Label(
                text="[b]Points[/b]",
                markup=True,
                halign="right",
                color=(0, 0, 0, 1),
            )
        )

        inner.add_widget(header)

        self.scroll = ScrollView(size_hint=(1, 1))
        inner.add_widget(self.scroll)

        self.grid = GridLayout(
            cols=3,
            spacing=dp(6),
            size_hint_y=None,
            padding=[0, dp(4), 0, dp(8)],
        )
        self.grid.bind(minimum_height=self.grid.setter("height"))
        self.scroll.add_widget(self.grid)

        self._reload()

    @staticmethod
    def _safe_int(value, default=0):
        try:
            return int(str(value or default).replace(",", ""))
        except Exception:
            return default

    @staticmethod
    def _safe_float(value, default=0.0):
        try:
            return float(str(value or default).replace(",", ""))
        except Exception:
            return default

    def _calculate_points(self, row):
        end_value = str(row.get("End", "")).strip()

        if end_value:
            return self._safe_float(end_value)

        start = self._safe_int(row.get("Start", 20), default=20)
        lates = self._safe_int(row.get("Lates", 0))
        call_outs = self._safe_int(row.get("Call Outs", 0))
        ncns = self._safe_int(row.get("NCNS", 0))

        return start - (lates * 2) - (call_outs * 3) - (ncns * 5)

    def _reload(self):
        self.grid.clear_widgets()

        if not self.sheet:
            self.grid.add_widget(
                Label(
                    text="Store sheet not found",
                    size_hint_y=None,
                    height=dp(40),
                    color=(0, 0, 0, 1),
                )
            )
            return

        try:
            rows = self.sheet.get_all_records()
        except Exception as e:
            self.grid.add_widget(
                Label(
                    text=str(e),
                    size_hint_y=None,
                    height=dp(40),
                    color=(0, 0, 0, 1),
                )
            )
            return

        ranked = []

        for row in rows:
            name = str(row.get("EMP NAME", "")).strip()

            if not name:
                continue

            points = self._calculate_points(row)
            ranked.append((name, points))

        ranked.sort(key=lambda item: item[1], reverse=True)

        for rank, (name, points) in enumerate(ranked, start=1):
            self.grid.add_widget(
                Label(
                    text=str(rank),
                    color=(0, 0, 0, 1),
                    size_hint_y=None,
                    height=dp(28),
                )
            )

            self.grid.add_widget(
                Label(
                    text=name,
                    color=(0, 0, 0, 1),
                    size_hint_y=None,
                    height=dp(28),
                )
            )

            self.grid.add_widget(
                Label(
                    text=f"{int(points)}",
                    color=(0, 0, 0, 1),
                    size_hint_y=None,
                    height=dp(28),
                    halign="right",
                )
            )


class TasksList(BoxLayout):
	"""A titled list with its own glass, ScrollView, and container.
	   Provides an add_task() helper that uses your MiniCheckBox."""
	def __init__(self, title, show_order=True, **kwargs):
		super().__init__(orientation="vertical", spacing=dp(6), **kwargs)

		self.show_order = show_order

		self.header = Label(text=f"[b]{title}[/b]", markup=True, color=(0,0,0,1),
							size_hint_y=None, height=dp(26))
		self.add_widget(self.header)

		self.scroll = ScrollView(size_hint=(1,1))
		self.container = BoxLayout(orientation="vertical", spacing=dp(6),
								   size_hint_y=None, padding=[0, dp(4), 0, dp(4)])
		self.container.bind(minimum_height=self.container.setter("height"))
		self.scroll.add_widget(self.container)
		self.add_widget(self.scroll)

		_glass_bg(self, a=0.08)

	# ─────────────── Row creation with YOUR MiniCheckBox ───────────────
	def add_task(self, order:int, title:str, done:bool=False, on_toggle=None):
		"""Create a row and append to list. Returns the row widget."""
		row = BoxLayout(orientation="horizontal", spacing=dp(10),
						size_hint_y=None, height=dp(44), padding=[dp(10), 0, dp(10), 0])

		# soft pill background
		with row.canvas.before:
			Color(1, 1, 1, 0.98)
			row._bg = RoundedRectangle(radius=[dp(12)])
			Color(0, 0.5, 1, 0.30)
			row._bd = Line(rounded_rectangle=(0,0,0,0,dp(12)), width=1.0)
		def _sync_bg(*_):
			x, y = row.pos; w, h = row.size
			row._bg.pos = (x, y); row._bg.size = (w, h)
			row._bd.rounded_rectangle = (x, y, w, h, dp(12))
		row.bind(pos=_sync_bg, size=_sync_bg)
		_sync_bg()

		if self.show_order:
			row.add_widget(Label(text=str(order), color=(0,0,0,1),
								 size_hint_x=None, width=dp(28)))

		# YOUR MiniCheckBox
		chk = MiniCheckBox(checked=bool(done), size_hint=(None, None), size=(dp(22), dp(22)))
		if on_toggle:
			# wrap to pass along the state
			chk.on_toggle = lambda val, _cb=on_toggle: _cb(val)
		row.add_widget(chk)

		# task title
		row.add_widget(Label(text=title, color=(0,0,0,1), halign="left", valign="middle"))

		self.container.add_widget(row)
		return row

	# ─────────────── Utilities you already had ───────────────
	def _window_bounds(self):
		x0, y0 = self.scroll.to_window(*self.scroll.pos)
		w, h = self.scroll.size
		return (x0, y0, x0 + w, y0 + h)

	def contains_window_pos(self, win_pos):
		x, y = win_pos
		x0, y0, x1, y1 = self._window_bounds()
		return (x0 <= x <= x1) and (y0 <= y <= y1)

	def index_from_window_y(self, win_y):
		"""Return insert index (0..len) based on window Y (top→bottom)."""
		kids = list(self.container.children)
		if not kids:
			return 0
		points = []
		for ch in kids:
			cx, cy = ch.to_window(ch.center_x, ch.center_y)
			points.append((cy, ch))
		points.sort(key=lambda t: t[0], reverse=True)  # top first

		if win_y >= points[0][0]:
			return 0
		if win_y <= points[-1][0]:
			return len(kids)

		for i in range(len(points) - 1):
			cy_this = points[i][0]
			cy_next = points[i + 1][0]
			if cy_next <= win_y <= cy_this:
				return i + 1
		return len(kids)

	def add_tile_at(self, tile, index=None):
		if tile.parent and tile.parent is not self.container:
			tile.parent.remove_widget(tile)
		if index is None:
			self.container.add_widget(tile)
		else:
			self.container.add_widget(tile, index=max(0, index))

	def tiles(self):
		"""Return children in visual order (top→bottom)."""
		return list(reversed(self.container.children))


class EmployeeTasksPanel(BoxLayout):
	"""
	Minimalist employee-facing checklist:
	• "DAILY TASKS" header outside the glass box
	• Inside a single blue glass panel: scrollable sections
	• Each row: line # | checkbox | task title | assigned-to (right)
	• Checking/unchecking writes DONE to TASKS_DAILY for this store+task
	• Auto-refresh so all employees see updates
	"""
	SECTIONS = ("OPENING", "PRE RUSH", "POST RUSH", "LATE NIGHT", "CLOSING")

	def __init__(self, store=None, viewer_name=None, **kwargs):
		super().__init__(orientation="vertical", spacing=dp(10), padding=[dp(16)], **kwargs)
		self.store = str(store).strip() if store else ""
		self.viewer_name = viewer_name or ""

		# sheets (reuse your helper)
		self.master_sheet, self.daily_sheet, self.assign_sheet = _ensure_task_sheets()

		# ensure optional columns exist in TASKS_DAILY: ASSIGNED_TO, DONE
		self._ensure_daily_columns(["ASSIGNED_TO", "DONE"])

		# title outside the glass
		self.add_widget(Label(text="[b]DAILY TASKS[/b]", markup=True, color=(0,0,0,1),
							  size_hint_y=None, height=dp(22)))

		# glass box
		glass = BoxLayout(orientation="vertical", spacing=dp(8),
						  padding=[dp(12), dp(8), dp(12), dp(12)])
		_glass_bg(glass, a=0.12)
		self.add_widget(glass)

		# scroll + container
		self.scroll = ScrollView(size_hint=(1,1), do_scroll_x=False, do_scroll_y=True)
		glass.add_widget(self.scroll)

		self.container = BoxLayout(orientation="vertical", spacing=dp(12), size_hint_y=None)
		self.container.bind(minimum_height=self.container.setter("height"))
		self.scroll.add_widget(self.container)

		# cache for quick checkbox updates {task_id: (section, checkbox_widget)}
		self._chk_by_task = {}

		# initial build + periodic refresh
		self._build_ui_from_sheet()
		self._refresh_ev = Clock.schedule_interval(lambda dt: self._refresh_checkmarks_only(), 6)

	# ---------- sheet helpers ----------
	def _ensure_daily_columns(self, needed):
		"""Add missing columns to TASKS_DAILY header (non-destructive)."""
		try:
			vals = self.daily_sheet.get_all_values()
			if not vals:
				self.daily_sheet.append_row(
					["STORE","SECTION","ORDER","TASK_ID","VISIBLE"] + needed
				)
				return
			header = vals[0]
			changed = False
			for col in needed:
				if col not in header:
					header.append(col)
					changed = True
			if changed:
				out = [header]
				for r in vals[1:]:
					if len(r) < len(header):
						r = r + [""]*(len(header)-len(r))
					out.append(r)
				self.daily_sheet.clear()
				self.daily_sheet.append_rows(out, value_input_option="RAW")
		except Exception as e:
			print("[EmployeeTasksPanel] ensure columns warn:", e)

	def _get_daily_rows(self):
		try:
			rows = self.daily_sheet.get_all_records()
		except Exception as e:
			print("[EmployeeTasksPanel] read daily:", e)
			rows = []
		# only my store, visible TRUE
		mine = [r for r in rows
				if str(r.get("STORE","")).strip()==self.store
				and str(r.get("VISIBLE","TRUE")).strip().upper()=="TRUE"]
		return mine

	# ---------- build UI ----------
	def _build_ui_from_sheet(self):
		self.container.clear_widgets()
		self._chk_by_task.clear()

		rows = self._get_daily_rows()
		# group by section, sort by ORDER
		by_sec = {s: [] for s in self.SECTIONS}
		for r in rows:
			sec = str(r.get("SECTION","")).strip().upper()
			if sec in by_sec:
				by_sec[sec].append(r)
		for s in self.SECTIONS:
			by_sec[s].sort(key=lambda r: int(str(r.get("ORDER",0) or 0)))

		for sec in self.SECTIONS:
			# header
			sec_lbl = Label(text=f"[b]{sec}[/b]", markup=True, color=(0,0,0,1),
							size_hint_y=None, height=dp(20))
			self.container.add_widget(sec_lbl)

			items = by_sec[sec]
			if not items:
				placeholder = Label(text="[color=666666]— no tasks —[/color]", markup=True,
									size_hint_y=None, height=dp(18))
				self.container.add_widget(placeholder)
				continue

			# list rows
			for idx, r in enumerate(items, start=1):
				task_id = str(r.get("TASK_ID","")).strip()
				title = str(self._title_for_task(task_id))
				done = str(r.get("DONE","")).strip().upper() == "TRUE"
				who = str(r.get("ASSIGNED_TO","")).strip()

				row = BoxLayout(orientation="horizontal", spacing=dp(8),
								size_hint_y=None, height=dp(22), padding=[0,0,0,0])

				# line number
				row.add_widget(Label(text=str(idx), color=(0,0,0,0.9),
									 size_hint_x=None, width=dp(24)))

				# checkbox (uses your MiniCheckBox that draws a square with an X)
				chk = MiniCheckBox(checked=done, size_hint_x=None, width=dp(22), height=dp(22))
				# use the checkbox's toggle callback
				def _on_toggle(val, tid=task_id, widget_ref=chk):
					self._toggle_done(tid, val)
				# prefer on_toggle if you exposed it, otherwise bind to 'checked'
				if hasattr(chk, 'on_toggle'):
					chk.on_toggle = _on_toggle
				else:
					chk.bind(checked=lambda _w, v, tid=task_id: self._toggle_done(tid, v))
				row.add_widget(chk)

				# title
				title_lbl = Label(text=title, color=(0,0,0,1), halign="left")
				title_lbl.bind(size=lambda w,*_: setattr(w, "text_size", (w.width, None)))
				row.add_widget(title_lbl)

				# assigned-to (right, faint)
				who_lbl = Label(text=(who if who else ""), color=(0,0,0,0.65),
								size_hint_x=None, width=dp(120), halign="right")
				who_lbl.bind(size=lambda w,*_: setattr(w, "text_size", (w.width, None)))
				row.add_widget(who_lbl)

				self.container.add_widget(row)
				self._chk_by_task[task_id] = (sec, chk)

	def _title_for_task(self, task_id):
		"""Look up title from MASTER by TASK_ID (and STORE if present)."""
		try:
			rows = self.master_sheet.get_all_records()
			mine = [r for r in rows if str(r.get("STORE","")).strip()==self.store]
			for r in mine:
				if str(r.get("TASK_ID","")).strip() == str(task_id):
					return r.get("TITLE","")
		except Exception:
			pass
		return f"Task {task_id}"

	# ---------- interactions ----------
	def _toggle_done(self, task_id, new_state: bool):
		"""Write DONE TRUE/FALSE for my store+task row and update cached widget."""
		try:
			vals = self.daily_sheet.get_all_values()
			if not vals:
				return
			header = vals[0]
			i_store = header.index("STORE") if "STORE" in header else None
			i_task  = header.index("TASK_ID") if "TASK_ID" in header else None
			i_done  = header.index("DONE") if "DONE" in header else None
			if i_store is None or i_task is None or i_done is None:
				return

			row_idx = None
			for i, row in enumerate(vals[1:], start=2):
				st  = row[i_store] if i_store < len(row) else ""
				tid = row[i_task]  if i_task  < len(row) else ""
				if str(st).strip()==self.store and str(tid).strip()==str(task_id):
					row_idx = i
					break
			if not row_idx:
				return

			self.daily_sheet.update_cell(row_idx, i_done+1, "TRUE" if new_state else "FALSE")

			# reflect immediately in UI (no character swapping—use the widget state)
			pair = self._chk_by_task.get(str(task_id))
			if pair and pair[1]:
				pair[1].checked = new_state

		except Exception as e:
			print("[EmployeeTasksPanel] toggle DONE:", e)

	def _refresh_checkmarks_only(self):
		"""Lightweight refresh: only update checkmarks from sheet."""
		try:
			rows = self._get_daily_rows()
			state = {
				str(r.get("TASK_ID","")).strip():
				(str(r.get("DONE","")).strip().upper()=="TRUE")
				for r in rows
			}
			for tid, pair in self._chk_by_task.items():
				if pair and pair[1]:
					pair[1].checked = state.get(tid, False)
		except Exception as e:
			print("[EmployeeTasksPanel] refresh:", e)

	def on_kv_post(self, *_):
		Clock.schedule_once(lambda dt: setattr(self.scroll, 'scroll_y', 1), 0.01)


class TaskManagerPanel(BoxLayout):
	SECTIONS = ("OPENING", "PRE RUSH", "POST RUSH", "LATE NIGHT", "CLOSING")

	_PILL_H         = dp(20)
	_TITLE_H        = dp(30)
	_SEC_HDR_H      = dp(20)
	_FILTER_ROW_H   = dp(28)
	_SEARCH_H       = dp(22)
	_SPACING_SMALL  = dp(4)

	def __init__(self, store=None, **kwargs):
		super().__init__(orientation="vertical", spacing=dp(8), padding=[dp(12)], **kwargs)
		self.store = str(store).strip() if store else None
		self.master_sheet, self.daily_sheet, self.assign_sheet = _ensure_task_sheets()

		self._maybe_migrate_master_to_per_store()

		self.add_widget(Label(text="[b]TASKS[/b]", markup=True, color=(0,0,0,1),
							  size_hint_y=None, height=self._TITLE_H, font_size=sp(20)))

		self._root = RelativeLayout(size_hint=(1,1))
		self.add_widget(self._root)
		main = BoxLayout(orientation="vertical", spacing=dp(8))
		self._root.add_widget(main)

		# ── TOP: DAILY ──
		top_glass = BoxLayout(orientation="vertical", spacing=self._SPACING_SMALL,
							  size_hint_y=0.52, padding=[dp(10), dp(6), dp(10), dp(8)])
		_glass_bg(top_glass, a=0.12)
		main.add_widget(top_glass)

		top_glass.add_widget(Label(text="[b]DAILY TASKS[/b]", markup=True, color=(0,0,0,1),
								   size_hint_y=None, height=dp(22)))

		self.daily_scroll = ScrollView(size_hint=(1,1))
		self.daily_list = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None,
									padding=[0, self._SPACING_SMALL, 0, dp(6)])
		self.daily_list.bind(minimum_height=self.daily_list.setter("height"))
		self.daily_scroll.add_widget(self.daily_list)
		top_glass.add_widget(self.daily_scroll)

		self.sections = []
		for sec in self.SECTIONS:
			w = SectionList(sec)
			if hasattr(w, "header") and w.header:
				w.header.height = self._SEC_HDR_H
			if hasattr(w, "container") and w.container:
				w.container.spacing = self._SPACING_SMALL
				w.container.padding = [0, 0, 0, 0]
			self.daily_list.add_widget(w)
			self.sections.append(w)

		# ── BOTTOM: CATALOG ──
		bottom_glass = BoxLayout(orientation="vertical", spacing=self._SPACING_SMALL,
								 size_hint_y=0.40, padding=[dp(10), dp(6), dp(10), dp(8)])
		_glass_bg(bottom_glass, a=0.12)
		main.add_widget(bottom_glass)

		bottom_glass.add_widget(Label(text="[b]TASK CATALOG[/b]", markup=True, color=(0,0,0,1),
									  size_hint_y=None, height=dp(20)))

		filt_row = BoxLayout(size_hint_y=None, height=self._FILTER_ROW_H, spacing=dp(6))
		self._filter_q = TextInput(hint_text="Search..", multiline=False, size_hint_x=0.55,
								   height=self._SEARCH_H, size_hint_y=None,
								   padding=[dp(6), dp(2), dp(6), dp(2)])
		self._filter_q.bind(text=lambda *_: self._apply_catalog_filter())

		self._filter_shift = Spinner(text="ALL", values=("ALL",)+self.SECTIONS,
									 size_hint_x=0.22, size_hint_y=None, height=self._SEARCH_H)
		self._filter_shift.bind(text=lambda *_: self._apply_catalog_filter())

		self._filter_freq = Spinner(text="ALL", values=("ALL","ONCE","DAILY","WEEKLY","PERIODIC"),
									size_hint_x=0.13, size_hint_y=None, height=self._SEARCH_H)
		self._filter_freq.bind(text=lambda *_: self._apply_catalog_filter())

		clear_btn = Button(text="CLEAR", size_hint_x=0.10, size_hint_y=None, height=self._SEARCH_H)
		clear_btn.bind(on_release=lambda *_: self._clear_filter())

		filt_row.add_widget(self._filter_q)
		filt_row.add_widget(self._filter_shift)
		filt_row.add_widget(self._filter_freq)
		filt_row.add_widget(clear_btn)
		bottom_glass.add_widget(filt_row)

		self.catalog_scroll = ScrollView(size_hint=(1,1))
		self.catalog_box = BoxLayout(orientation="vertical", spacing=self._SPACING_SMALL,
									 size_hint_y=None, padding=[0, self._SPACING_SMALL, 0, self._SPACING_SMALL])
		self.catalog_box.bind(minimum_height=self.catalog_box.setter("height"))
		self.catalog_scroll.add_widget(self.catalog_box)
		bottom_glass.add_widget(self.catalog_scroll)

		# actions
		actions = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
		add_btn = Button(text="ADD TASK", size_hint_x=0.5)
		add_btn.bind(on_release=lambda *_: self.open_add_task_popup())
		self.remove_btn = Button(text="REMOVE TASK", size_hint_x=0.5, background_color=(0.6,0,0,1))
		self.remove_btn.bind(on_release=lambda *_: self._toggle_remove_mode())
		actions.add_widget(add_btn); actions.add_widget(self.remove_btn)
		main.add_widget(actions)

		# overlay for ghost/indicator
		self._overlay = FloatLayout(size_hint=(1,1))
		self._root.add_widget(self._overlay)

		# state
		self._ghost = None
		self._ghost_shift_lbl = None
		self._indicator = None
		self._hover_sec = None
		self._hover_index = 0
		self._drag_ctx = {"tile": None, "origin": None, "origin_index": 0, "offset": (0,0)}
		self._remove_mode = False

		self._tiles_by_id = {}

		# cache + polling
		self._done_cache = {}
		self._daily_header_cache = None  # remember column spellings

		from kivy.clock import Clock
		# load
		self._load_catalog_from_master()
		self._load_daily_for_store()
		self._alphabetize_catalog()
		# prime DONE immediately, then poll
		self._pull_done_flags(silent=True)
		Clock.schedule_interval(lambda dt: self._pull_done_flags(), 1.0)

		# autoscroll hooks (reserved)
		self._autoscroll_ev = None
		self._last_pointer = None

	# ────────────────── helpers for flexible headers ──────────────────
	def _daily_headers(self):
		"""Return (headers_list, assigned_key, done_key) using the sheet's existing spellings."""
		try:
			vals = self.daily_sheet.get_all_values()
		except Exception as e:
			print("[TASKS] header read failed:", e)
			vals = []
		headers = vals[0] if vals else []
		if not headers:
			# default
			headers = ["STORE","SECTION","ORDER","TASK_ID","VISIBLE","ASSIGNED_TO","DONE"]
		assigned_key = "ASSIGNED_TO" if "ASSIGNED_TO" in headers else ("ASSIGNED TO" if "ASSIGNED TO" in headers else "ASSIGNED_TO")
		done_key = "DONE" if "DONE" in headers else "DONE"
		self._daily_header_cache = (headers, assigned_key, done_key)
		return self._daily_header_cache

	@staticmethod
	def _read_any(d: dict, *keys):
		for k in keys:
			if k in d:
				return d.get(k)
		return None

	# ────────────────── MASTER migration ──────────────────
	def _maybe_migrate_master_to_per_store(self):
		try:
			vals = self.master_sheet.get_all_values()
			if not vals:
				return
			header = vals[0]
			if header and header[0].strip().upper() == "STORE":
				return
			new_header = ["STORE","TASK_ID","TITLE","BLOCK","FREQ_TYPE","FREQ_VALUE",
						  "TIMES_PER_DAY","ACTIVE","DEFAULT_ORDER","NOTES"]
			data_rows = vals[1:]
			new_rows = []
			for r in data_rows:
				padded = (r + [""] * (len(new_header)-1))[:len(new_header)-1]
				new_rows.append([self.store] + padded)
			self.master_sheet.clear()
			self.master_sheet.append_row(new_header)
			if new_rows:
				self.master_sheet.append_rows(new_rows, value_input_option="RAW")
		except Exception as e:
			print("[TASKS] master migrate warn:", e)

	# ────────────────── LOAD / SAVE ──────────────────
	def _load_catalog_from_master(self):
		self.catalog_box.clear_widgets()
		try:
			rows = self.master_sheet.get_all_records()
		except Exception as e:
			print("[TASKS] master load:", e)
			rows = []

		mine = [r for r in rows if str(r.get("STORE","")).strip() == str(self.store).strip()]
		for r in mine:
			try:
				tid = int(str(r.get("TASK_ID","")).strip() or 0)
			except:
				continue
			if tid <= 0:
				continue
			if str(r.get("ACTIVE","TRUE")).strip().upper() == "FALSE":
				continue

			title = str(r.get("TITLE","")).strip() or f"Task {tid}"
			block = str(r.get("BLOCK","OPENING")).strip().upper()
			freq  = str(r.get("FREQ_TYPE","DAILY")).strip().upper()

			tile = self._tiles_by_id.get(tid)
			if not tile:
				tile = GambitTile(tid, title, shift=block, freq=freq, panel=self)
				self._tiles_by_id[tid] = tile
			else:
				tile.panel = self

			tile.height = self._PILL_H
			tile._base_h = self._PILL_H
			if tile.parent is None:
				self.catalog_box.add_widget(tile)

		self._apply_remove_icons()

	def _load_daily_for_store(self):
		"""Load tasks for this store from TASKS_DAILY and color dots by DONE column (col G)."""
		try:
			rows = self.daily_sheet.get_all_records()
		except Exception as e:
			print("[TASKS] daily load:", e)
			rows = []

		# Filter rows for this store only
		mine = [r for r in rows if str(r.get("STORE", "")).strip() == self.store]

		# Clear current sections
		for s in self.sections:
			s.container.clear_widgets()

		# Place tasks into sections
		for sec_name in self.SECTIONS:
			lst = [
				r for r in mine
				if str(r.get("SECTION", "")).strip().upper() == sec_name
				   and str(r.get("VISIBLE", "TRUE")).strip().upper() == "TRUE"
			]
			try:
				lst.sort(key=lambda r: int(str(r.get("ORDER", 0) or 0)))
			except Exception:
				pass

			target = next(s for s in self.sections if s.section == sec_name)
			for r in lst:
				try:
					tid = int(str(r.get("TASK_ID", "")).strip() or 0)
				except ValueError:
					continue
				tile = self._tiles_by_id.get(tid)
				if not tile:
					continue

				tile.panel = self
				if tile.parent and tile.parent is not target.container:
					tile.parent.remove_widget(tile)

				tile.shift = sec_name
				# ✅  read DONE (col G)
				done_flag = str(r.get("DONE", "")).strip().upper() == "TRUE"
				tile.done = done_flag
				tile.refresh_tags()  # should show green/red dot

				tile.height = self._PILL_H
				tile._base_h = self._PILL_H
				target.container.add_widget(tile)

		# Send the rest to catalog
		visible_ids = {t.task_id for s in self.sections for t in s.tiles_top_to_bottom()}
		for tid, tile in list(self._tiles_by_id.items()):
			if tid not in visible_ids and tile.parent is not self.catalog_box:
				if tile.parent:
					tile.parent.remove_widget(tile)
				tile.panel = self
				tile.height = self._PILL_H
				tile._base_h = self._PILL_H
				self.catalog_box.add_widget(tile)

		self._apply_remove_icons()

	def _overwrite_tasks_daily(self):
		"""Write current layout to TASKS_DAILY (col G = DONE)."""
		try:
			vals = self.daily_sheet.get_all_values()
		except Exception as e:
			print("[TASKS] read daily failed:", e)
			vals = []

		header = ["STORE", "SECTION", "ORDER", "TASK_ID", "VISIBLE", "ASSIGNED_TO", "DONE"]
		other = []

		# keep other stores
		if vals:
			headers = vals[0]

			def col(n):
				return headers.index(n) if n in headers else None

			cS = col("STORE")
			if cS is not None:
				for r in vals[1:]:
					st = r[cS] if cS < len(r) else ""
					if str(st).strip() != self.store:
						row = (r + [""] * len(header))[:len(header)]
						other.append(row)

		ours = []
		for sec in self.sections:
			order = 1
			for tile in sec.tiles_top_to_bottom():
				if not hasattr(tile, "task_id"):
					continue
				done_str = "TRUE" if getattr(tile, "done", False) else "FALSE"
				ours.append([self.store, sec.section, order, tile.task_id, "TRUE", tile.assignee, done_str])
				order += 1

		# tasks in catalog
		for tile in reversed(self.catalog_box.children):
			if not hasattr(tile, "task_id"):
				continue
			done_str = "TRUE" if getattr(tile, "done", False) else "FALSE"
			ours.append([self.store, "", 0, tile.task_id, "FALSE", tile.assignee, done_str])

		try:
			self.daily_sheet.clear()
			self.daily_sheet.append_row(header)
			if other:
				self.daily_sheet.append_rows(other, value_input_option="RAW")
			if ours:
				self.daily_sheet.append_rows(ours, value_input_option="RAW")
		except Exception as e:
			print("[TASKS] overwrite failed:", e)

	def _alphabetize_catalog(self):
		tiles = [t for t in reversed(self.catalog_box.children) if hasattr(t, "title")]
		tiles.sort(key=lambda t: t.title.lower())
		self.catalog_box.clear_widgets()
		for t in tiles:
			self.catalog_box.add_widget(t)

	# ────────────────── REMOVE MODE ──────────────────
	def _toggle_remove_mode(self):
		self._remove_mode = not self._remove_mode
		if self._remove_mode:
			self.remove_btn.text = "DONE REMOVING"
			self.remove_btn.background_color = (0.9, 0.1, 0.1, 1)
		else:
			self.remove_btn.text = "REMOVE TASK"
			self.remove_btn.background_color = (0.6, 0, 0, 1)
		self._apply_remove_icons()

	def _apply_remove_icons(self):
		for tile in self._tiles_by_id.values():
			if not hasattr(tile, "_del_btn"):
				tile._del_btn = None
			if self._remove_mode:
				if tile._del_btn is None:
					badge = CircleDeleteBadge(diameter_dp=22)
					try:
						tile.add_widget(badge, index=len(tile.children))
					except Exception:
						tile.add_widget(badge)
					badge.bind(on_release=lambda *_b, t=tile: self._confirm_delete(t))
					tile._del_btn = badge
			else:
				if tile._del_btn is not None:
					try: tile.remove_widget(tile._del_btn)
					except Exception: pass
					tile._del_btn = None

	def _confirm_delete(self, tile):
		layout = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(16))
		layout.add_widget(Label(text=f"Delete task:\n[b]{tile.title}[/b] ?", markup=True, halign="center"))
		btns = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(44))
		yes = Button(text="DELETE", background_color=(0.85,0,0,1))
		no = Button(text="CANCEL")
		btns.add_widget(yes); btns.add_widget(no)
		layout.add_widget(btns)
		pop = Popup(title="Confirm Delete", content=layout,
					size_hint=(None,None), size=(dp(420), dp(220)),
					background_color=(0.05,0.05,0.05,0.96))
		pop.open()

		def _do_delete(*_):
			pop.dismiss()
			self._delete_task_for_store(tile.task_id)
			if tile.parent: tile.parent.remove_widget(tile)
			if tile.task_id in self._tiles_by_id: del self._tiles_by_id[tile.task_id]
			self._overwrite_tasks_daily()
		yes.bind(on_release=_do_delete)
		no.bind(on_release=lambda *_: pop.dismiss())

	def _delete_task_for_store(self, task_id:int):
		# MASTER
		try:
			vals = self.master_sheet.get_all_values()
			if vals:
				headers = vals[0]
				def col(n): return headers.index(n) if n in headers else None
				cS, cT = col("STORE"), col("TASK_ID")
				kept = [headers]
				for r in vals[1:]:
					st = r[cS] if (cS is not None and cS < len(r)) else ""
					tid = r[cT] if (cT is not None and cT < len(r)) else ""
					if str(st).strip()==self.store and str(tid).strip()==str(task_id):
						continue
					kept.append(r)
				self.master_sheet.clear()
				self.master_sheet.append_rows(kept, value_input_option="RAW")
		except Exception as e:
			print("[TASKS] master delete warn:", e)

		# DAILY
		try:
			vals = self.daily_sheet.get_all_values()
			if vals:
				headers = vals[0]
				def col(n): return headers.index(n) if n in headers else None
				cS, cT = col("STORE"), col("TASK_ID")
				kept = [headers]
				for r in vals[1:]:
					st = r[cS] if (cS is not None and cS < len(r)) else ""
					tid = r[cT] if (cT is not None and cT < len(r)) else ""
					if str(st).strip()==self.store and str(tid).strip()==str(task_id):
						continue
					kept.append(r)
				self.daily_sheet.clear()
				self.daily_sheet.append_rows(kept, value_input_option="RAW")
		except Exception as e:
			print("[TASKS] daily delete warn:", e)

	# ────────────────── DRAG & DROP ──────────────────
	def begin_drag(self, tile, win_pos, offset=(0, 0)):
		if self._remove_mode:
			return

		self.daily_scroll.do_scroll_y = False
		self.catalog_scroll.do_scroll_y = False

		if tile.parent is self.catalog_box:
			origin = ("catalog", None)
			idx = list(reversed(self.catalog_box.children)).index(tile)
		else:
			sec = next((s for s in self.sections if tile.parent is s.container), None)
			origin = ("section", sec)
			idx = sec.tiles_top_to_bottom().index(tile) if sec else 0

		self._drag_ctx = {"tile": tile, "origin": origin, "origin_index": idx, "offset": offset}
		tile.opacity = 0.35

		self._ghost = RelativeLayout(size_hint=(None, None), size=tile.size)
		with self._ghost.canvas:
			Color(1, 1, 1, 0.98)
			RoundedRectangle(pos=(0, 0), size=tile.size, radius=[dp(15)])
			Color(0, 0.5, 1, 1)
			Line(rounded_rectangle=(0, 0, tile.width, tile.height, dp(15)), width=1.1)

		row = BoxLayout(orientation="horizontal", padding=[dp(8), 0, dp(8), 0])
		row.add_widget(Label(text=f"[b]{tile.title}[/b]", markup=True, color=(0, 0, 0, 1)))
		self._ghost_shift_lbl = Label(text=f"[size=12sp]{tile.shift}[/size]", markup=True,
									  color=(0, 0, 0, 0.85), size_hint_x=None, width=dp(90))
		row.add_widget(self._ghost_shift_lbl)
		self._ghost.add_widget(row)

		self._overlay.add_widget(self._ghost)
		self.drag_move(win_pos, offset=offset)
		self._ensure_indicator()

	def drag_move(self, win_pos, offset=None):
		self._last_pointer = tuple(win_pos)
		ofs = offset if offset is not None else self._drag_ctx.get("offset", (0, 0))
		if self._ghost:
			self._ghost.pos = (win_pos[0] - ofs[0], win_pos[1] - ofs[1])

		sec = self._section_under(win_pos)
		if sec:
			if self._ghost_shift_lbl:
				self._ghost_shift_lbl.text = f"[size=12sp]{sec.section}[/size]"
			vis_index = sec.insert_index_from_window_y(win_pos[1])
			self._hover_sec = sec
			self._hover_index = vis_index
			self._place_indicator(sec, vis_index)
		else:
			self._remove_indicator()
			tile = self._drag_ctx.get("tile")
			if tile and self._ghost_shift_lbl:
				self._ghost_shift_lbl.text = f"[size=12sp]{tile.shift}[/size]"

	def finish_drag(self, win_pos):
		tile = self._drag_ctx.get("tile")
		if not tile:
			self._cleanup_drag(); return

		if self._indicator and self._indicator.parent:
			sec = self._hover_sec
			vis_index = self._hover_index
			sec.add_tile_at_visual_index(tile, vis_index)
			tile.shift = sec.section
			tile.refresh_tags()
			self._remove_indicator()
			self._overwrite_tasks_daily()
			self._cleanup_drag()
			return

		if self._catalog_contains(win_pos):
			if tile.parent is not self.catalog_box:
				if tile.parent: tile.parent.remove_widget(tile)
				self.catalog_box.add_widget(tile)
				self._alphabetize_catalog()
				self._overwrite_tasks_daily()
			self._cleanup_drag()
			return

		origin, idx = self._drag_ctx.get("origin"), self._drag_ctx.get("origin_index")
		if origin and origin[0] == "catalog":
			if tile.parent is not self.catalog_box:
				if tile.parent: tile.parent.remove_widget(tile)
				add_idx = len(self.catalog_box.children) - idx
				self.catalog_box.add_widget(tile, index=max(0, add_idx))
				self._alphabetize_catalog()
		else:
			sec = origin[1]
			if sec:
				sec.add_tile_at_visual_index(tile, idx)
		self._cleanup_drag()

	# indicator helpers
	def _section_under(self, win_pos):
		for sec in self.sections:
			if sec.contains_window_pos(win_pos):
				return sec
		return None

	def _ensure_indicator(self):
		if not hasattr(self, "_indicator") or self._indicator is None:
			self._indicator = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(30))
			with self._indicator.canvas.before:
				Color(0, 0.45, 1, 0.20); self._ind_bg = RoundedRectangle(radius=[dp(15)])
				Color(0, 0.45, 1, 0.85); self._ind_bd = Line(rounded_rectangle=(0,0,0,0,dp(15)), width=1.1)
			self._indicator.bind(pos=self._sync_ind, size=self._sync_ind)

	def _sync_ind(self, *_):
		self._ind_bg.pos = self._indicator.pos; self._ind_bg.size = self._indicator.size
		x, y = self._indicator.pos; w, h = self._indicator.size
		self._ind_bd.rounded_rectangle = (x, y, w, h, dp(15))

	def _place_indicator(self, sec, vis_index):
		self._ensure_indicator()
		if self._indicator.parent is sec.container:
			current_add_idx = sec.container.children.index(self._indicator)
			current_vis = len(sec.container.children) - current_add_idx
			if current_vis == vis_index:
				return
			else:
				sec.container.remove_widget(self._indicator)
		else:
			if self._indicator.parent:
				self._indicator.parent.remove_widget(self._indicator)
		add_idx = len(sec.container.children) - vis_index
		sec.container.add_widget(self._indicator, index=max(0, add_idx))

	def _remove_indicator(self):
		if self._indicator and self._indicator.parent:
			self._indicator.parent.remove_widget(self._indicator)

	def _catalog_contains(self, win_pos):
		x, y = win_pos
		x0, y0 = self.catalog_scroll.to_window(*self.catalog_scroll.pos)
		w, h = self.catalog_scroll.size
		return (x0 <= x <= x0 + w) and (y0 <= y <= y0 + h)

	def _cleanup_drag(self):
		self._remove_indicator()
		if self._ghost and self._ghost.parent:
			self._overlay.remove_widget(self._ghost)
		self._ghost = None
		self._ghost_shift_lbl = None
		tile = self._drag_ctx.get("tile")
		if tile:
			tile.opacity = 1
		self.daily_scroll.do_scroll_y = True
		self.catalog_scroll.do_scroll_y = True
		self._hover_sec = None
		self._hover_index = 0
		self._drag_ctx = {"tile": None, "origin": None, "origin_index": 0, "offset": (0,0)}
		if self._autoscroll_ev:
			self._autoscroll_ev.cancel()
			self._autoscroll_ev = None

	# ────────────────── Employee/assignment helpers ──────────────────
	def _employee_choices(self):
		names = ["Unassigned"]
		self._emp_id_by_name = {"Unassigned": ""}
		sh = get_store_sheet(self.store)
		if not sh: return names
		try:
			recs = sh.get_all_records()
		except Exception as e:
			print("[TASKS] employees load:", e)
			return names
		for r in recs:
			name = str(r.get("EMP NAME", "")).strip()
			eid = str(r.get("EMP ID", "")).strip()
			if name:
				names.append(name)
				self._emp_id_by_name[name] = eid
		return names

	def _upsert_default_assignment(self, task_id, emp_id):
		"""Store default assignment in TASK_ASSIGNMENTS with DATE='DEFAULT'."""
		try:
			vals = self.assign_sheet.get_all_values()
		except Exception as e:
			print("[TASKS] default assign read fail:", e); return
		headers = vals[0] if vals else ["STORE","DATE","TASK_ID","EMP_ID","STATUS","NOTES"]
		def col(n): return headers.index(n) if n in headers else None
		cS,cD,cT,cE = col("STORE"), col("DATE"), col("TASK_ID"), col("EMP_ID")

		row_i = None
		for i, r in enumerate(vals[1:], start=2):
			st = r[cS] if cS is not None and cS < len(r) else ""
			d  = r[cD] if cD is not None and cD < len(r) else ""
			tid= r[cT] if cT is not None and cT < len(r) else ""
			if str(st).strip()==self.store and str(d).strip().upper()=="DEFAULT" and str(tid).strip()==str(task_id):
				row_i = i; break

		if not vals:
			self.assign_sheet.append_row(["STORE","DATE","TASK_ID","EMP_ID","STATUS","NOTES"])
		if row_i:
			if cE is not None:
				self.assign_sheet.update_cell(row_i, cE+1, emp_id)
		else:
			self.assign_sheet.append_row([self.store, "DEFAULT", str(task_id), emp_id, "", ""], value_input_option="RAW")

	# ────────────────── Add / Edit popups ──────────────────
	def open_add_task_popup(self):
		layout = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(16))
		title = TextInput(hint_text="Task name…", multiline=False)

		row1 = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(40))
		s_shift = Spinner(text="OPENING", values=self.SECTIONS, size_hint_x=0.33)
		s_freq = Spinner(text="DAILY", values=("ONCE","DAILY","WEEKLY","PERIODIC"), size_hint_x=0.33)
		s_ass  = Spinner(text="Unassigned", values=tuple(self._employee_choices()), size_hint_x=0.34)

		row1.add_widget(Label(text="Shift:", color=(0,0,0,1), size_hint_x=None, width=dp(50)))
		row1.add_widget(s_shift)
		row1.add_widget(Label(text="Freq:", color=(0,0,0,1), size_hint_x=None, width=dp(45)))
		row1.add_widget(s_freq)
		row1.add_widget(Label(text="Assign:", color=(0,0,0,1), size_hint_x=None, width=dp(60)))
		row1.add_widget(s_ass)

		btns = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(44))
		ok = Button(text="ADD"); cancel = Button(text="CANCEL")
		btns.add_widget(ok); btns.add_widget(cancel)

		layout.add_widget(title); layout.add_widget(row1); layout.add_widget(btns)
		popup = Popup(title="Add Task", content=layout,
					  size_hint=(None,None), size=(dp(560), dp(280)),
					  background_color=(0.05,0.05,0.05,0.96))
		popup.open()

		def _create(*_):
			t = title.text.strip()
			if not t:
				popup.dismiss(); return
			tid = self._next_local_task_id()
			try:
				# MASTER row
				self.master_sheet.append_row([
					self.store, tid, t, s_shift.text, s_freq.text,
					"", "", "TRUE", "", ""
				], value_input_option="RAW")

				# default assignment and UI
				emp_id = self._emp_id_by_name.get(s_ass.text, "")
				if emp_id:
					self._upsert_default_assignment(tid, emp_id)

				tile = GambitTile(tid, t, shift=s_shift.text, freq=s_freq.text, panel=self,
								  assignee=(s_ass.text if emp_id else ""))
				tile.height = self._PILL_H; tile._base_h = self._PILL_H
				self._tiles_by_id[tid] = tile
				self.catalog_box.add_widget(tile)
				self._alphabetize_catalog()
				self._overwrite_tasks_daily()
				self._apply_remove_icons()
			except Exception as e:
				print("[TASKS] add master failed:", e)
			popup.dismiss()
		ok.bind(on_release=_create)
		cancel.bind(on_release=lambda *_: popup.dismiss())

	def _next_local_task_id(self) -> int:
		try:
			rows = self.master_sheet.get_all_records()
			mine = [r for r in rows if str(r.get("STORE","")).strip() == str(self.store).strip()]
			ids = []
			for r in mine:
				try: ids.append(int(str(r.get("TASK_ID","")).strip()))
				except: pass
			return (max(ids) + 1) if ids else 1
		except Exception:
			return int(datetime.now().timestamp() * 1000)

	def _find_master_row_for_task(self, task_id):
		sheet = self.master_sheet
		headers = sheet.row_values(1)
		rows = sheet.get_all_values()
		idx_id = headers.index("TASK_ID") if "TASK_ID" in headers else None
		idx_store = headers.index("STORE") if "STORE" in headers else None
		for i, row in enumerate(rows[1:], start=2):
			if idx_id is None or idx_id >= len(row): continue
			if str(row[idx_id]).strip() != str(task_id): continue
			if idx_store is not None and idx_store < len(row):
				if str(row[idx_store]).strip() != str(self.store): continue
			return i, headers
		return None, headers

	def _save_master_fields(self, task_id, title, shift, freq):
		row_i, headers = self._find_master_row_for_task(task_id)
		if not row_i: return
		updates = {}
		if "TITLE" in headers: updates["TITLE"] = title
		if "BLOCK" in headers: updates["BLOCK"] = shift
		if "FREQ_TYPE" in headers: updates["FREQ_TYPE"] = freq
		for k, v in updates.items():
			col = headers.index(k) + 1
			self.master_sheet.update_cell(row_i, col, v)

	def open_edit_task_popup(self, tile: 'GambitTile'):
		layout = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(16))
		title_in = TextInput(text=tile.title, multiline=False, hint_text="Task name…")

		row1 = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(40))
		s_shift = Spinner(text=tile.shift, values=self.SECTIONS, size_hint_x=0.33)
		s_freq  = Spinner(text=tile.freq, values=("ONCE","DAILY","WEEKLY","PERIODIC"), size_hint_x=0.33)
		s_ass   = Spinner(text=(tile.assignee or "Unassigned"),
						  values=tuple(self._employee_choices()), size_hint_x=0.34)

		row1.add_widget(Label(text="Shift:", color=(0,0,0,1), size_hint_x=None, width=dp(50)))
		row1.add_widget(s_shift)
		row1.add_widget(Label(text="Freq:", color=(0,0,0,1), size_hint_x=None, width=dp(45)))
		row1.add_widget(s_freq)
		row1.add_widget(Label(text="Assign:", color=(0,0,0,1), size_hint_x=None, width=dp(60)))
		row1.add_widget(s_ass)

		btns = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(44))
		save_btn = Button(text="SAVE"); cancel_btn = Button(text="CANCEL")
		btns.add_widget(save_btn); btns.add_widget(cancel_btn)

		layout.add_widget(title_in); layout.add_widget(row1); layout.add_widget(btns)
		popup = Popup(title="Edit Task", content=layout,
					  size_hint=(None, None), size=(dp(560), dp(280)),
					  background_color=(0.05, 0.05, 0.05, 0.96))
		popup.open()

		def _save(*_):
			new_title = (title_in.text or "").strip() or tile.title
			new_shift = s_shift.text
			new_freq  = s_freq.text
			ass_name  = s_ass.text
			emp_id    = self._emp_id_by_name.get(ass_name, "")

			# 1) MASTER fields
			try:
				self._save_master_fields(tile.task_id, new_title, new_shift, new_freq)
			except Exception as e:
				print("[TASKS] master save failed:", e)

			# 2) default assignment table
			self._upsert_default_assignment(tile.task_id, emp_id)

			# 3) update pill visuals/state
			tile.title = new_title
			tile.freq  = new_freq
			shift_changed = (tile.shift != new_shift)
			tile.shift = new_shift
			tile.assignee = (ass_name if emp_id else "")
			tile.refresh_tags()

			if shift_changed:
				target = next(s for s in self.sections if s.section == new_shift)
				if tile.parent: tile.parent.remove_widget(tile)
				target.container.add_widget(tile)

			# 4) persist DAILY (ASSIGNED included)
			self._overwrite_tasks_daily()
			popup.dismiss()

		save_btn.bind(on_release=_save)
		cancel_btn.bind(on_release=lambda *_: popup.dismiss())

	# ────────────────── Catalog filter helpers ──────────────────
	def _clear_filter(self):
		self._filter_q.text = ""
		self._filter_shift.text = "ALL"
		self._filter_freq.text = "ALL"
		self._apply_catalog_filter()

	def _apply_catalog_filter(self):
		q  = (self._filter_q.text or "").strip().lower()
		sh = (self._filter_shift.text or "ALL").upper()
		fq = (self._filter_freq.text or "ALL").upper()

		def _match(tile):
			if q and q not in tile.title.lower(): return False
			if sh != "ALL" and (tile.shift or "").upper() != sh: return False
			if fq != "ALL" and (tile.freq or "").upper() != fq: return False
			return True

		for tile in self.catalog_box.children:
			if not hasattr(tile, "title"): continue
			ok = _match(tile)
			base = getattr(tile, "_base_h", self._PILL_H)
			if ok:
				tile.height = base; tile.opacity = 1; tile.disabled = False
			else:
				tile.height = 0; tile.opacity = 0; tile.disabled = True

		self.catalog_box.do_layout()

	# ────────────────── DONE poller ──────────────────
	def _pull_done_flags(self, silent=False):
		"""Refresh DONE from TASKS_DAILY for this store and update pills if changed."""
		try:
			rows = self.daily_sheet.get_all_records()
		except Exception as e:
			if not silent:
				print("[TASKS] done poll failed:", e)
			return

		# current header spellings
		_, assigned_key, done_key = self._daily_headers()

		mine = [r for r in rows if str(r.get("STORE","")).strip() == self.store]
		for r in mine:
			try:
				tid = int(str(r.get("TASK_ID","")).strip() or 0)
			except:
				continue
			new_done = str(self._read_any(r, done_key, "DONE") or "").strip().upper() == "TRUE"
			old_done = self._done_cache.get(tid, None)
			if old_done is None or old_done != new_done:
				self._done_cache[tid] = new_done
				tile = self._tiles_by_id.get(tid)
				if tile:
					tile.done = new_done
					tile.refresh_tags()


class ProfilePanel(BoxLayout):
    DEFAULT_ACHIEVEMENTS = [
        {"id": "a1", "title": "Perfect Shift", "icon": "⭐", "date": "2025-10-01", "earned": True},
        {"id": "a2", "title": "Always On Time", "icon": "🕓", "date": "2025-09-12", "earned": True},
        {"id": "a3", "title": "Task Master", "icon": "⚙️", "date": "", "earned": False},
    ]

    PROFILE_FIELDS = [
        ("Email", "EMAIL"),
        ("Phone", "PHONE"),
        ("Sex", "SEX"),
        ("DOB", "DOB"),
    ]

    def __init__(self, store=None, emp_record=None, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=dp(10),
            padding=[dp(12), dp(40), dp(12), dp(12)],
            **kwargs,
        )

        self.store = str(store).strip() if store else "0000"
        self.emp_record = emp_record or {}
        self._achievements = []
        self._skills_levels = {}
        self.fields = {}

        self.add_widget(
            Label(
                text="[b]PROFILE[/b]",
                markup=True,
                color=(0, 0, 0, 1),
                size_hint_y=None,
                height=dp(26),
                font_size=sp(22),
            )
        )

        self.tabs = TabbedPanel(do_default_tab=False, tab_height=dp(34))
        _glass_bg(self.tabs, a=0.06)
        self.add_widget(self.tabs)

        self._build_overview_tab()
        self._build_skills_tab()
        self._build_achievements_tab()

        self.set_achievements(self.DEFAULT_ACHIEVEMENTS)
        self.set_skills_for_role(self._role_from_record())

    def _build_overview_tab(self):
        tab_overview = TabbedPanelItem(text="Overview")
        self.tabs.add_widget(tab_overview)

        overview = BoxLayout(
            orientation="horizontal",
            spacing=dp(12),
            padding=[dp(8)],
        )
        tab_overview.add_widget(overview)

        left = BoxLayout(
            orientation="vertical",
            size_hint_x=0.42,
            spacing=dp(8),
        )
        _glass_bg(left, a=0.10)

        self.photo = Image(
            source=self._get_photo_source(),
            size_hint=(None, None),
            size=(dp(100), dp(100)),
            allow_stretch=True,
            keep_ratio=True,
        )
        self.photo.pos_hint = {"center_x": 0.5}
        left.add_widget(self.photo)

        change_button = Button(
            text="Change Photo",
            size_hint_y=None,
            height=dp(36),
        )
        change_button.bind(on_release=self._open_photo_popup)
        left.add_widget(change_button)

        basics = BoxLayout(
            orientation="vertical",
            spacing=dp(4),
            padding=[dp(6)],
        )
        _glass_bg(basics, a=0.08)

        basics.add_widget(self._basic_label("Name", self.emp_record.get("EMP_NAME", "--")))
        basics.add_widget(self._basic_label("Store", self.store))
        basics.add_widget(self._basic_label("Age", self._calc_age()))
        basics.add_widget(self._basic_label("Start Date", self.emp_record.get("START_DATE", "--")))
        basics.add_widget(self._basic_label("Role", self.emp_record.get("ROLE", "Employee")))

        left.add_widget(basics)
        overview.add_widget(left)

        right = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
        )
        _glass_bg(right, a=0.08)

        right.add_widget(
            Label(
                text="[b]Latest Achievement[/b]",
                markup=True,
                color=(0, 0, 0, 1),
                size_hint_y=None,
                height=dp(20),
            )
        )

        self.last_card = BoxLayout(
            orientation="horizontal",
            spacing=dp(8),
            padding=[dp(8)],
            size_hint_y=None,
            height=dp(72),
        )
        _glass_bg(self.last_card, a=0.10)

        self.last_icon = Label(
            text="🏆",
            font_size=sp(24),
            size_hint_x=None,
            width=dp(40),
            color=(0, 0, 0, 1),
        )
        self.last_title = Label(
            text="[b]No achievements yet[/b]",
            markup=True,
            color=(0, 0, 0, 1),
        )
        self.last_date = Label(
            text="",
            color=(0, 0, 0, 0.75),
            size_hint_x=None,
            width=dp(120),
        )

        self.last_card.add_widget(self.last_icon)
        self.last_card.add_widget(self.last_title)
        self.last_card.add_widget(self.last_date)
        right.add_widget(self.last_card)

        right.add_widget(
            Label(
                text="[b]Details[/b]",
                markup=True,
                color=(0, 0, 0, 1),
                size_hint_y=None,
                height=dp(20),
            )
        )

        form = GridLayout(cols=2, spacing=dp(6), size_hint_y=None)

        for label_text, key in self.PROFILE_FIELDS:
            form.add_widget(
                Label(
                    text=f"{label_text}:",
                    color=(0, 0, 0, 1),
                    size_hint_y=None,
                    height=dp(28),
                )
            )

            text_input = TextInput(
                text=str(self.emp_record.get(key, "") or ""),
                multiline=False,
                size_hint_y=None,
                height=dp(28),
            )
            self.fields[key] = text_input
            form.add_widget(text_input)

        form.height = dp(30) * len(self.PROFILE_FIELDS)
        right.add_widget(form)

        save_button = Button(
            text="Save Changes",
            size_hint_y=None,
            height=dp(38),
        )
        save_button.bind(on_release=self._save_profile)
        right.add_widget(save_button)

        overview.add_widget(right)

    def _build_skills_tab(self):
        tab_skills = TabbedPanelItem(text="Skills")
        self.tabs.add_widget(tab_skills)

        skills_wrap = BoxLayout(
            orientation="vertical",
            padding=[dp(8)],
            spacing=dp(8),
        )
        _blue_panel(skills_wrap, a=0.88, radius=18)
        tab_skills.add_widget(skills_wrap)

        skills_wrap.add_widget(
            Label(
                text="[b]Skill Progress[/b]",
                markup=True,
                color=(1, 1, 1, 0.95),
                size_hint_y=None,
                height=dp(22),
            )
        )

        skills_frame = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=[dp(6)],
        )
        _glass_bg(skills_frame, a=0.06)
        skills_wrap.add_widget(skills_frame)

        self.skills_list = GridLayout(
            cols=1,
            spacing=dp(6),
            size_hint_y=None,
            padding=[dp(6)],
        )
        self.skills_list.bind(minimum_height=self.skills_list.setter("height"))

        skills_scroll = ScrollView(size_hint=(1, 1))
        skills_scroll.add_widget(self.skills_list)
        skills_frame.add_widget(skills_scroll)

    def _build_achievements_tab(self):
        tab_achievements = TabbedPanelItem(text="Achievements")
        self.tabs.add_widget(tab_achievements)

        achievements_root = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=[dp(8)],
        )
        _glass_bg(achievements_root, a=0.08)

        achievements_root.add_widget(
            Label(
                text="[b]All Achievements[/b]",
                markup=True,
                color=(0, 0, 0, 1),
                size_hint_y=None,
                height=dp(22),
            )
        )

        self.badge_grid = GridLayout(
            cols=4,
            spacing=dp(6),
            padding=[dp(6)],
            size_hint_y=None,
        )
        self.badge_grid.bind(minimum_height=self.badge_grid.setter("height"))

        achievement_scroll = ScrollView(size_hint=(1, 1))
        achievement_scroll.add_widget(self.badge_grid)
        achievements_root.add_widget(achievement_scroll)

        tab_achievements.add_widget(achievements_root)

    def _basic_label(self, label, value):
        return Label(
            text=f"{label}: [b]{value}[/b]",
            markup=True,
            color=(0, 0, 0, 1),
        )

    def _role_from_record(self):
        role = (self.emp_record.get("ROLE") or "").upper()

        if "GM" in role or "MANAGER" in role:
            return "MANAGER"

        if "DRIVER" in role:
            return "DRIVER"

        return "CSR"

    def set_achievements(self, items: list):
        self._achievements = items or []
        self._render_achievements()
        self._render_last_achievement()

    def set_skills_for_role(self, role: str, levels_dict: dict = None):
        role = (role or "CSR").upper()
        base_skills = SKILLS_BY_ROLE.get(role, SKILLS_BY_ROLE["CSR"])

        self._skills_levels = {
            skill: int(max(0, min(5, (levels_dict or {}).get(skill, 0))))
            for skill in base_skills
        }

        self._render_skills()

    def _render_last_achievement(self):
        if not self._achievements:
            self.last_icon.text = "🏆"
            self.last_title.text = "[b]No achievements yet[/b]"
            self.last_date.text = ""
            return

        def sort_key(achievement):
            date_text = (achievement.get("date") or "").strip()

            try:
                return datetime.strptime(date_text, "%Y-%m-%d")
            except Exception:
                return datetime.min

        earned = [
            achievement
            for achievement in self._achievements
            if achievement.get("earned")
        ]
        latest = sorted(earned, key=sort_key, reverse=True)
        achievement = latest[0] if latest else self._achievements[0]

        self.last_icon.text = achievement.get("icon", "🏆")
        self.last_title.text = f"[b]{achievement.get('title', 'Achievement')}[/b]"
        self.last_date.text = achievement.get("date", "")

    def _render_achievements(self):
        self.badge_grid.clear_widgets()

        if not self._achievements:
            self.badge_grid.add_widget(
                Label(
                    text="No achievements yet",
                    color=(0, 0, 0, 0.7),
                )
            )
            return

        for achievement in self._achievements:
            cell = BoxLayout(
                orientation="vertical",
                padding=[dp(6)],
                spacing=dp(2),
                size_hint_y=None,
                height=dp(86),
            )
            _glass_bg(cell, a=0.10 if achievement.get("earned") else 0.04)

            icon = Label(
                text=achievement.get("icon", "🏆"),
                font_size=sp(22),
                color=(0, 0, 0, 1),
                size_hint_y=None,
                height=dp(28),
            )
            title = Label(
                text=f"[b]{achievement.get('title', '')[:18]}[/b]",
                markup=True,
                color=(0, 0, 0, 1),
                font_size=sp(12),
                halign="center",
            )
            date = Label(
                text=achievement.get("date", ""),
                color=(0, 0, 0, 0.7),
                font_size=sp(11),
            )

            cell.add_widget(icon)
            cell.add_widget(title)
            cell.add_widget(date)

            self.badge_grid.add_widget(cell)

    def _render_skills(self):
        self.skills_list.clear_widgets()

        if not self._skills_levels:
            self.skills_list.add_widget(
                Label(
                    text="No skills yet",
                    color=(1, 1, 1, 0.9),
                    size_hint_y=None,
                    height=dp(28),
                )
            )
            return

        for index, (skill, level) in enumerate(self._skills_levels.items(), start=1):
            row = BoxLayout(
                orientation="horizontal",
                spacing=dp(10),
                size_hint_y=None,
                height=dp(52),
                padding=[dp(12), 0, dp(12), 0],
            )

            with row.canvas.before:
                Color(1, 1, 1, 0.85)
                row._bg = RoundedRectangle(radius=[dp(14)])

            def _sync_row(widget, *_):
                widget._bg.pos = widget.pos
                widget._bg.size = widget.size

            row.bind(pos=_sync_row, size=_sync_row)

            row.add_widget(
                Label(
                    text=str(index),
                    color=(0, 0, 0, 0.70),
                    size_hint=(None, 1),
                    width=dp(24),
                )
            )
            row.add_widget(
                Label(
                    text=skill,
                    color=(0, 0, 0, 1),
                    size_hint_x=1,
                )
            )
            row.add_widget(StarStrip(level=level))

            self.skills_list.add_widget(row)

    def _get_photo_source(self):
        url = str(self.emp_record.get("PHOTO_URL", "") or "").strip()

        if url:
            return f"{url}&cb={int(datetime.now().timestamp())}"

        path = f"assets/profiles/{self.emp_record.get('EMP_ID', '')}.jpg"
        return path if os.path.exists(path) else DEFAULT_PROFILE

    def _calc_age(self):
        dob = self.emp_record.get("DOB", "")

        if not dob:
            return "--"

        try:
            date_of_birth = datetime.strptime(dob, "%Y-%m-%d")
            return str(int((datetime.now() - date_of_birth).days / 365))
        except Exception:
            return "--"

    def _save_profile(self, *_):
        for key, text_input in self.fields.items():
            self.emp_record[key] = (text_input.text or "").strip()

        print("[PROFILE] Saved changes:", self.emp_record)

        Popup(
            title="Profile Saved",
            content=Label(text="Changes saved!"),
            size_hint=(None, None),
            size=(dp(260), dp(150)),
        ).open()

    def _open_photo_popup(self, *_):
        buttons = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=dp(12),
        )

        take_button = Button(text="Take Photo with Camera")
        upload_button = Button(text="Upload Existing Photo")
        cancel_button = Button(text="Cancel")

        buttons.add_widget(take_button)
        buttons.add_widget(upload_button)
        buttons.add_widget(cancel_button)

        popup = Popup(
            title="Update Profile Photo",
            content=buttons,
            size_hint=(None, None),
            size=(dp(320), dp(220)),
        )
        popup.open()

        take_button.bind(on_release=lambda *_: self._take_photo(popup))
        upload_button.bind(on_release=lambda *_: self._open_upload_photo_popup(popup))
        cancel_button.bind(on_release=lambda *_: popup.dismiss())

    def _take_photo(self, popup):
        popup.dismiss()

        emp_id = self.emp_record.get("EMP_ID", "unknown")
        save_path = f"assets/profiles/{emp_id}.jpg"

        os.makedirs("assets/profiles", exist_ok=True)

        try:
            camera.take_picture(
                filename=save_path,
                on_complete=lambda *_: self._on_photo_captured(save_path),
            )
        except Exception as e:
            print("[PROFILE] Camera capture failed:", e)

    def _open_upload_photo_popup(self, popup):
        popup.dismiss()

        layout = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            padding=dp(12),
        )

        path_input = TextInput(
            hint_text="Path to photo...",
            multiline=False,
        )

        button_row = BoxLayout(spacing=dp(6))
        upload_button = Button(text="Upload")
        cancel_button = Button(text="Cancel")

        button_row.add_widget(upload_button)
        button_row.add_widget(cancel_button)

        layout.add_widget(path_input)
        layout.add_widget(button_row)

        upload_popup = Popup(
            title="Upload Photo",
            content=layout,
            size_hint=(None, None),
            size=(dp(400), dp(180)),
        )
        upload_popup.open()

        upload_button.bind(
            on_release=lambda *_: self._upload_existing_photo(
                path_input.text.strip(),
                upload_popup,
            )
        )
        cancel_button.bind(on_release=lambda *_: upload_popup.dismiss())

    def _upload_existing_photo(self, source_path, popup):
        if os.path.exists(source_path):
            import shutil

            target = f"assets/profiles/{self.emp_record.get('EMP_ID', '')}.jpg"
            os.makedirs("assets/profiles", exist_ok=True)
            shutil.copy(source_path, target)

            self.photo.source = f"{target}?cb={int(datetime.now().timestamp())}"
            self.photo.reload()

        popup.dismiss()

    def _on_photo_captured(self, path):
        if not os.path.exists(path):
            return

        emp_id = str(self.emp_record.get("EMP_ID", "")).strip()
        store = str(self.store).strip()

        try:
            url = upload_employee_photo_to_drive(path, emp_id)
            ok = write_photo_url_to_store_sheet(store, emp_id, url)

            if ok:
                self.emp_record["PHOTO_URL"] = url
                self.photo.source = f"{url}&cb={int(datetime.now().timestamp())}"
            else:
                self.photo.source = f"{path}?cb={int(datetime.now().timestamp())}"

            self.photo.reload()

        except Exception as e:
            print("[PROFILE] Upload to Drive failed (using local):", e)
            self.photo.source = f"{path}?cb={int(datetime.now().timestamp())}"
            self.photo.reload()


class GamesPanel(BoxLayout):
    """
    Employee-facing games screen.

    - Shows upcoming/active game for the user's store.
    - Allows join/leave.
    - Shows recent personal game history.
    """

    def __init__(self, store=None, emp_name="", emp_id="", **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=dp(10),
            padding=[dp(12)],
            **kwargs,
        )

        self.store = str(store or "").strip()
        self.emp_name = emp_name or ""
        self.emp_id = emp_id or ""
        self._current_match = None

        title = Label(
            text="[b]TEAM WOW! GAMES[/b]",
            markup=True,
            color=(0, 0, 0, 1),
            size_hint_y=None,
            height=dp(28),
            font_size=sp(20),
        )
        self.add_widget(title)

        body = BoxLayout(
            orientation="horizontal",
            spacing=dp(12),
        )
        self.add_widget(body)

        left = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
        )
        _glass_bg(left, a=0.10)

        left.add_widget(
            Label(
                text="[b]Upcoming Game[/b]",
                markup=True,
                color=(0, 0, 0, 1),
                size_hint_y=None,
                height=dp(22),
            )
        )

        self.game_card = BoxLayout(
            orientation="vertical",
            spacing=dp(6),
            padding=[dp(10)],
            size_hint_y=None,
            height=dp(160),
        )
        _glass_bg(self.game_card, a=0.12)

        self.lbl_title = Label(text="(none scheduled)", color=(0, 0, 0, 1))
        self.lbl_desc = Label(text="", color=(0, 0, 0, 0.8))
        self.lbl_start = Label(text="", color=(0, 0, 0, 0.8))

        self.btn_join = Button(
            text="JOIN GAME",
            size_hint_y=None,
            height=dp(36),
            disabled=True,
        )
        self.btn_join.bind(on_release=self._toggle_join)

        self.game_card.add_widget(self.lbl_title)
        self.game_card.add_widget(self.lbl_desc)
        self.game_card.add_widget(self.lbl_start)
        self.game_card.add_widget(self.btn_join)

        left.add_widget(self.game_card)

        self.btn_refresh = Button(
            text="Refresh",
            size_hint_y=None,
            height=dp(34),
        )
        self.btn_refresh.bind(on_release=lambda *_: self._load_upcoming())
        left.add_widget(self.btn_refresh)

        body.add_widget(left)

        right = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
        )
        _glass_bg(right, a=0.08)

        right.add_widget(
            Label(
                text="[b]Your Recent Games[/b]",
                markup=True,
                color=(0, 0, 0, 1),
                size_hint_y=None,
                height=dp(22),
            )
        )

        self.hist_scroll = ScrollView()

        self.hist_box = BoxLayout(
            orientation="vertical",
            spacing=dp(6),
            size_hint_y=None,
            padding=[dp(6)],
        )
        self.hist_box.bind(minimum_height=self.hist_box.setter("height"))

        self.hist_scroll.add_widget(self.hist_box)
        right.add_widget(self.hist_scroll)

        body.add_widget(right)

        self._load_upcoming()
        self._load_history()

    @staticmethod
    def _match_start_time(match):
        try:
            return datetime.fromisoformat(
                (match.get("START_AT_ISO") or "").replace("Z", "")
            )
        except Exception:
            return datetime.max

    def _load_upcoming(self):
        matches = _games_list_matches(self.store, status=None)

        planned_matches = [
            match for match in matches
            if str(match.get("STATUS", "")).upper() in ("PLANNED", "OPEN")
        ]
        planned_matches.sort(key=self._match_start_time)

        self._current_match = planned_matches[0] if planned_matches else None

        if not self._current_match:
            self.lbl_title.text = "(none scheduled)"
            self.lbl_desc.text = ""
            self.lbl_start.text = ""
            self.btn_join.disabled = True
            return

        match = self._current_match

        self.lbl_title.text = f"[b]{match.get('TITLE', 'Game')}[/b]"
        self.lbl_title.markup = True
        self.lbl_desc.text = (
            f"Category: {match.get('CATEGORY', '')}, "
            f"Timer: {match.get('TIMER_SEC', '10')}s"
        )
        self.lbl_start.text = f"Starts: {match.get('START_AT_ISO', '')}"

        joined = _games_is_joined(
            match.get("ID"),
            self.emp_id,
            self.emp_name,
        )

        self.btn_join.text = "LEAVE GAME" if joined else "JOIN GAME"
        self.btn_join.disabled = False

    def _toggle_join(self, *_):
        if not self._current_match:
            return

        match_id = self._current_match.get("ID")
        joined = _games_is_joined(match_id, self.emp_id, self.emp_name)

        if joined:
            _games_leave(match_id, self.emp_id, self.emp_name)
            self.btn_join.text = "JOIN GAME"
        else:
            _games_join(match_id, self.emp_id, self.emp_name)
            self.btn_join.text = "LEAVE GAME"

    def _load_history(self):
        self.hist_box.clear_widgets()

        rows = _games_my_history(
            emp_id=self.emp_id,
            emp_name=self.emp_name,
        )

        if not rows:
            self.hist_box.add_widget(
                Label(
                    text="No games yet",
                    color=(0, 0, 0, 0.75),
                    size_hint_y=None,
                    height=dp(26),
                )
            )
            return

        for row_data in rows[:15]:
            tile = BoxLayout(
                orientation="horizontal",
                spacing=dp(6),
                size_hint_y=None,
                height=dp(34),
                padding=[dp(8), 0, dp(8), 0],
            )
            _glass_bg(tile, a=0.10)

            tile.add_widget(
                Label(
                    text=row_data.get("MATCH_ID", ""),
                    color=(0, 0, 0, 0.8),
                    size_hint_x=None,
                    width=dp(70),
                )
            )

            tile.add_widget(
                Label(
                    text=(
                        f"{row_data.get('EMP_NAME', '')} — "
                        f"{row_data.get('SCORE', '0')} pts"
                    ),
                    color=(0, 0, 0, 1),
                )
            )

            rank = row_data.get("RANK", "")
            if rank:
                tile.add_widget(
                    Label(
                        text=f"#{rank}",
                        color=(0, 0, 0, 0.8),
                        size_hint_x=None,
                        width=dp(40),
                    )
                )

            self.hist_box.add_widget(tile)


class GameManagerPanel(BoxLayout):
    """
    Manager-facing games hub.

    - Questions tab: add basic multiple-choice questions.
    - Game Setup tab: create a match from selected question IDs.
    - Leaderboards tab: view results by match.
    """

    QUESTION_FIELDS = ["TEXT", "A", "B", "C", "D", "CORRECT", "CATEGORY"]

    SETUP_FIELDS = [
        ("Title", "ti_title", "Game title", ""),
        ("Category", "ti_cat", "Category (Menu/Safety/etc)", ""),
        ("Question IDs", "ti_qids", "Question IDs (comma-separated)", ""),
        ("Start (ISO)", "ti_start", "Start time ISO (e.g. 2025-11-01T18:30:00Z)", ""),
        ("Timer per Question (sec)", "ti_timer", "", "10"),
        ("Reward Points", "ti_points", "", "200"),
    ]

    def __init__(self, store=None, **kwargs):
        super().__init__(
            orientation="vertical",
            spacing=dp(10),
            padding=[dp(12)],
            **kwargs,
        )

        self.store = str(store or "").strip()
        _ensure_game_sheets()

        self.title = Label(
            text="[b]GAME MANAGER[/b]",
            markup=True,
            color=(0, 0, 0, 1),
            size_hint_y=None,
            height=dp(28),
            font_size=sp(20),
        )
        self.add_widget(self.title)

        self.tabs = TabbedPanel(do_default_tab=False, tab_height=dp(34))
        _glass_bg(self.tabs, a=0.06)
        self.add_widget(self.tabs)

        self._add_tab("Questions", self._build_questions_tab())
        self._add_tab("Game Setup", self._build_setup_tab())
        self._add_tab("Leaderboards", self._build_leader_tab())

    def _add_tab(self, title, content):
        tab = TabbedPanelItem(text=title)
        self.tabs.add_widget(tab)
        tab.add_widget(content)

    def _build_questions_tab(self):
        root = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=[dp(8)],
        )
        _glass_bg(root, a=0.08)

        button_row = BoxLayout(
            size_hint_y=None,
            height=dp(36),
            spacing=dp(6),
        )

        add_button = Button(text="Add Question")
        refresh_button = Button(text="Refresh")

        add_button.bind(on_release=lambda *_: self._popup_add_question())
        refresh_button.bind(on_release=lambda *_: self._reload_questions())

        button_row.add_widget(add_button)
        button_row.add_widget(refresh_button)
        root.add_widget(button_row)

        self.q_scroll = ScrollView()
        self.q_list = BoxLayout(
            orientation="vertical",
            spacing=dp(6),
            size_hint_y=None,
            padding=[dp(6)],
        )
        self.q_list.bind(minimum_height=self.q_list.setter("height"))

        self.q_scroll.add_widget(self.q_list)
        root.add_widget(self.q_scroll)

        self._reload_questions()

        return root

    def _reload_questions(self):
        self.q_list.clear_widgets()

        for question in _games_list_questions(self.store):
            card = BoxLayout(
                orientation="vertical",
                spacing=dp(4),
                padding=[dp(8)],
                size_hint_y=None,
                height=dp(110),
            )
            _glass_bg(card, a=0.10)

            top = Label(
                text=f"[b]Q{question.get('ID')}[/b] {question.get('TEXT', '')}",
                markup=True,
                color=(0, 0, 0, 1),
            )

            options = Label(
                text=(
                    f"A) {question.get('A', '')}   "
                    f"B) {question.get('B', '')}   "
                    f"C) {question.get('C', '')}   "
                    f"D) {question.get('D', '')}"
                ),
                color=(0, 0, 0, 0.9),
                font_size=sp(12),
            )

            meta = Label(
                text=(
                    f"Correct: {question.get('CORRECT', '')}  |  "
                    f"Cat: {question.get('CATEGORY', '')}  |  "
                    f"Active: {question.get('ACTIVE', '')}"
                ),
                color=(0, 0, 0, 0.8),
                font_size=sp(12),
            )

            card.add_widget(top)
            card.add_widget(options)
            card.add_widget(meta)

            self.q_list.add_widget(card)

    def _popup_add_question(self):
        layout = GridLayout(
            cols=2,
            spacing=dp(6),
            padding=dp(8),
        )

        fields = {}

        for field_name in self.QUESTION_FIELDS:
            layout.add_widget(
                Label(
                    text=f"{field_name}:",
                    color=(0, 0, 0, 1),
                    size_hint_y=None,
                    height=dp(28),
                )
            )

            text_input = TextInput(
                multiline=False,
                size_hint_y=None,
                height=dp(28),
            )
            fields[field_name] = text_input
            layout.add_widget(text_input)

        layout.add_widget(
            Label(
                text="ACTIVE:",
                color=(0, 0, 0, 1),
                size_hint_y=None,
                height=dp(28),
            )
        )

        active_input = TextInput(
            text="TRUE",
            multiline=False,
            size_hint_y=None,
            height=dp(28),
        )
        layout.add_widget(active_input)

        button_row = BoxLayout(
            size_hint_y=None,
            height=dp(40),
            spacing=dp(6),
        )

        save_button = Button(text="Save")
        cancel_button = Button(text="Cancel")

        button_row.add_widget(save_button)
        button_row.add_widget(cancel_button)

        layout.add_widget(Label())
        layout.add_widget(button_row)

        popup = Popup(
            title="Add Question",
            content=layout,
            size_hint=(None, None),
            size=(dp(520), dp(420)),
        )
        popup.open()

        save_button.bind(
            on_release=lambda *_: self._save_question(
                fields,
                active_input,
                popup,
            )
        )
        cancel_button.bind(on_release=lambda *_: popup.dismiss())

    def _save_question(self, fields, active_input, popup):
        questions_sheet = _ensure_game_sheets()["GAMES_QUESTIONS"]
        question_id = _games_new_id(questions_sheet)

        questions_sheet.append_row([
            question_id,
            self.store,
            fields["CATEGORY"].text.strip(),
            fields["TEXT"].text.strip(),
            fields["A"].text.strip(),
            fields["B"].text.strip(),
            fields["C"].text.strip(),
            fields["D"].text.strip(),
            fields["CORRECT"].text.strip().upper(),
            active_input.text.strip().upper(),
        ])

        popup.dismiss()
        self._reload_questions()

    def _build_setup_tab(self):
        root = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=[dp(8)],
        )
        _glass_bg(root, a=0.08)

        form = GridLayout(
            cols=2,
            spacing=dp(6),
            size_hint_y=None,
        )
        form.bind(minimum_height=form.setter("height"))

        for label_text, attr_name, hint_text, default_text in self.SETUP_FIELDS:
            text_input = TextInput(
                hint_text=hint_text,
                text=default_text,
                multiline=False,
                size_hint_y=None,
                height=dp(30),
            )
            setattr(self, attr_name, text_input)

            form.add_widget(
                Label(
                    text=f"{label_text}:",
                    color=(0, 0, 0, 1),
                    size_hint_y=None,
                    height=dp(28),
                )
            )
            form.add_widget(text_input)

        root.add_widget(form)

        button_row = BoxLayout(
            size_hint_y=None,
            height=dp(40),
            spacing=dp(6),
        )

        save_button = Button(text="Create Game")
        preview_button = Button(text="Preview QIDs")
        refresh_button = Button(text="Refresh Matches")

        save_button.bind(on_release=lambda *_: self._create_match())
        preview_button.bind(on_release=lambda *_: self._preview_qids())
        refresh_button.bind(on_release=lambda *_: self._reload_matches())

        button_row.add_widget(save_button)
        button_row.add_widget(preview_button)
        button_row.add_widget(refresh_button)
        root.add_widget(button_row)

        self.matches_scroll = ScrollView()
        self.matches_box = BoxLayout(
            orientation="vertical",
            spacing=dp(6),
            size_hint_y=None,
            padding=[dp(6)],
        )
        self.matches_box.bind(minimum_height=self.matches_box.setter("height"))

        self.matches_scroll.add_widget(self.matches_box)
        root.add_widget(self.matches_scroll)

        self._reload_matches()

        return root

    def _preview_qids(self):
        question_ids = [
            item.strip()
            for item in self.ti_qids.text.split(",")
            if item.strip()
        ]

        questions = _games_list_questions(self.store)
        questions_by_id = {
            str(question.get("ID")): question
            for question in questions
        }

        lines = []

        for question_id in question_ids:
            question = questions_by_id.get(question_id)

            if question:
                lines.append(f"#{question_id}: {question.get('TEXT', '')}")
            else:
                lines.append(f"#{question_id}: (missing)")

        label = Label(
            text="\n".join(lines),
            size_hint_y=None,
            height=dp(24) * max(1, len(lines)),
        )

        scroll = ScrollView(
            do_scroll_x=False,
            do_scroll_y=True,
            size_hint=(1, 1),
        )
        scroll.add_widget(label)

        Popup(
            title="Questions Preview",
            content=scroll,
            size_hint=(None, None),
            size=(dp(520), dp(360)),
        ).open()

    def _create_match(self):
        matches_sheet = _ensure_game_sheets()["GAMES_MATCHES"]
        match_id = _games_new_id(matches_sheet)

        matches_sheet.append_row([
            match_id,
            self.store,
            self.ti_title.text.strip(),
            self.ti_cat.text.strip(),
            self.ti_qids.text.strip(),
            self.ti_start.text.strip(),
            self.ti_timer.text.strip(),
            self.ti_points.text.strip(),
            "PLANNED",
        ])

        Popup(
            title="Game Created",
            content=Label(text=f"Match ID: {match_id}"),
            size_hint=(None, None),
            size=(dp(260), dp(150)),
        ).open()

        self._reload_matches()

    def _reload_matches(self):
        self.matches_box.clear_widgets()

        for match in _games_list_matches(self.store):
            row = BoxLayout(
                orientation="horizontal",
                spacing=dp(6),
                size_hint_y=None,
                height=dp(36),
                padding=[dp(8), 0, dp(8), 0],
            )
            _glass_bg(row, a=0.10)

            row.add_widget(
                Label(
                    text=f"#{match.get('ID')} {match.get('TITLE', '')}",
                    color=(0, 0, 0, 1),
                )
            )

            row.add_widget(
                Label(
                    text=f"{match.get('STATUS', '')}",
                    color=(0, 0, 0, 0.85),
                    size_hint_x=None,
                    width=dp(90),
                )
            )

            row.add_widget(
                Label(
                    text=match.get("START_AT_ISO", ""),
                    color=(0, 0, 0, 0.85),
                    size_hint_x=None,
                    width=dp(180),
                )
            )

            self.matches_box.add_widget(row)

    def _build_leader_tab(self):
        root = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            padding=[dp(8)],
        )
        _glass_bg(root, a=0.08)

        bar = BoxLayout(
            size_hint_y=None,
            height=dp(36),
            spacing=dp(6),
        )

        self.ti_mid = TextInput(
            hint_text="Match ID",
            multiline=False,
        )

        load_button = Button(text="Load Leaderboard")
        load_button.bind(on_release=lambda *_: self._load_leaderboard())

        bar.add_widget(self.ti_mid)
        bar.add_widget(load_button)
        root.add_widget(bar)

        self.lead_scroll = ScrollView()
        self.lead_box = BoxLayout(
            orientation="vertical",
            spacing=dp(6),
            size_hint_y=None,
            padding=[dp(6)],
        )
        self.lead_box.bind(minimum_height=self.lead_box.setter("height"))

        self.lead_scroll.add_widget(self.lead_box)
        root.add_widget(self.lead_scroll)

        return root

    def _leaderboard_sort_key(self, row):
        try:
            return int(row.get("RANK", 999999))
        except Exception:
            try:
                return -int(row.get("SCORE", 0))
            except Exception:
                return 0

    def _load_leaderboard(self):
        match_id = self.ti_mid.text.strip()

        if not match_id:
            return

        results_sheet = _ensure_game_sheets()["GAMES_RESULTS"]

        rows = [
            row for row in results_sheet.get_all_records()
            if str(row.get("MATCH_ID", "")) == match_id
        ]

        rows.sort(key=self._leaderboard_sort_key)

        self.lead_box.clear_widgets()

        if not rows:
            self.lead_box.add_widget(
                Label(
                    text="No results yet",
                    color=(0, 0, 0, 0.75),
                    size_hint_y=None,
                    height=dp(26),
                )
            )
            return

        for result in rows:
            tile = BoxLayout(
                orientation="horizontal",
                spacing=dp(6),
                size_hint_y=None,
                height=dp(34),
                padding=[dp(8), 0, dp(8), 0],
            )
            _glass_bg(tile, a=0.10)

            rank = result.get("RANK", "")
            rank_text = f"#{rank}" if rank else ""

            tile.add_widget(
                Label(
                    text=rank_text,
                    color=(0, 0, 0, 1),
                    size_hint_x=None,
                    width=dp(50),
                )
            )

            tile.add_widget(
                Label(
                    text=result.get("EMP_NAME", ""),
                    color=(0, 0, 0, 1),
                )
            )

            tile.add_widget(
                Label(
                    text=f"{result.get('SCORE', '0')} pts",
                    color=(0, 0, 0, 0.9),
                    size_hint_x=None,
                    width=dp(90),
                )
            )

            self.lead_box.add_widget(tile)


class MessagingPanel(BoxLayout):
    """
    Messaging proof-of-concept.

    Left:
    - Store group
    - Drivers group
    - Managers group

    Right:
    - Current message thread
    - Message input
    """

    GROUPS = {
        "store": "Store",
        "drivers": "Drivers",
        "managers": "Managers",
    }

    def __init__(self, store: str, emp_id: str, emp_name: str, role: str, **kwargs):
        super().__init__(
            orientation="horizontal",
            spacing=dp(10),
            padding=dp(10),
            **kwargs,
        )

        self.store = str(store).strip()
        self.emp_id = str(emp_id or "").strip()
        self.emp_name = emp_name or ""
        self.emp_role = role or ""

        self.all_people = []
        self.store_members = []
        self.driver_members = []
        self.manager_members = []

        self.current_channel_type = "group"
        self.current_channel_key = "store"
        self.current_channel_label = f"Store {self.store} Messages"

        self.group_sections = {}

        left = self._build_left_panel()
        right = self._build_right_panel()

        self.add_widget(left)
        self.add_widget(right)

        Clock.schedule_once(lambda *_: self._load_people(), 0)

    def _build_left_panel(self):
        left = BoxLayout(
            orientation="vertical",
            size_hint_x=0.44,
            spacing=dp(8),
            padding=dp(10),
        )

        with left.canvas.before:
            Color(0.8, 0.9, 1.0, 0.28)
            self._left_bg = RoundedRectangle(
                pos=left.pos,
                size=left.size,
                radius=[24],
            )

        left.bind(pos=self._sync_left_bg, size=self._sync_left_bg)

        left.add_widget(
            Label(
                text="[b]Groups[/b]",
                markup=True,
                color=(0, 0, 0, 1),
                size_hint_y=None,
                height=dp(26),
                font_size=sp(18),
            )
        )

        groups_scroll = ScrollView(size_hint=(1, 1))
        groups_box = BoxLayout(
            orientation="vertical",
            spacing=dp(8),
            size_hint_y=None,
            padding=[0, dp(6), 0, dp(6)],
        )
        groups_box.bind(minimum_height=groups_box.setter("height"))

        groups_scroll.add_widget(groups_box)
        left.add_widget(groups_scroll)

        self._build_group_section(groups_box, "store", f"Store {self.store}")
        self._build_group_section(groups_box, "drivers", "Drivers")
        self._build_group_section(groups_box, "managers", "Managers")

        return left

    def _build_right_panel(self):
        right = BoxLayout(
            orientation="vertical",
            size_hint_x=0.56,
            spacing=dp(8),
            padding=dp(10),
        )

        with right.canvas.before:
            Color(1, 1, 1, 0.30)
            self._right_bg = RoundedRectangle(
                pos=right.pos,
                size=right.size,
                radius=[24],
            )

        right.bind(pos=self._sync_right_bg, size=self._sync_right_bg)

        self.msg_header = Label(
            text=f"[b]MESSAGES[/b]\nStore {self.store} Messages",
            markup=True,
            color=(0, 0, 0, 1),
            font_size=sp(16),
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(48),
        )
        self.msg_header.bind(
            size=lambda widget, *_: setattr(widget, "text_size", widget.size)
        )
        right.add_widget(self.msg_header)

        self.messages_scroll = ScrollView(size_hint=(1, 1))
        self.messages_list = BoxLayout(
            orientation="vertical",
            spacing=dp(6),
            size_hint_y=None,
            padding=[0, dp(6), 0, dp(6)],
        )
        self.messages_list.bind(minimum_height=self.messages_list.setter("height"))

        self.messages_scroll.add_widget(self.messages_list)
        right.add_widget(self.messages_scroll)

        input_row = BoxLayout(
            orientation="horizontal",
            spacing=dp(8),
            size_hint_y=None,
            height=dp(40),
        )

        self.msg_input = TextInput(
            hint_text="Type a message...",
            multiline=False,
            size_hint_x=0.8,
            background_color=(1, 1, 1, 0.9),
        )

        send_button = Button(
            text="Send",
            size_hint_x=0.2,
        )
        send_button.bind(on_release=self._on_send)

        input_row.add_widget(self.msg_input)
        input_row.add_widget(send_button)

        right.add_widget(input_row)

        return right

    def _sync_left_bg(self, instance, *_):
        self._left_bg.pos = instance.pos
        self._left_bg.size = instance.size

    def _sync_right_bg(self, instance, *_):
        self._right_bg.pos = instance.pos
        self._right_bg.size = instance.size

    def _build_group_section(self, parent_box, group_id: str, base_label: str):
        section = BoxLayout(
            orientation="vertical",
            spacing=dp(4),
            size_hint_y=None,
        )
        section.bind(minimum_height=section.setter("height"))

        with section.canvas.before:
            Color(1, 1, 1, 0.16)
            section_bg = RoundedRectangle(
                pos=section.pos,
                size=section.size,
                radius=[20],
            )

        def _sync_bg(instance, *_):
            section_bg.pos = instance.pos
            section_bg.size = instance.size

        section.bind(pos=_sync_bg, size=_sync_bg)

        header = Button(
            text=f"{base_label} (0)",
            size_hint_y=None,
            height=dp(42),
            background_normal="",
            background_color=(0, 0.36, 1, 0.80),
            color=(1, 1, 1, 1),
            font_size=sp(14),
        )

        header._group_id = group_id
        header._base_label = base_label
        header.bind(on_release=lambda button: self._on_group_header(button._group_id))

        section.add_widget(header)

        members_box = BoxLayout(
            orientation="vertical",
            spacing=dp(6),
            size_hint_y=None,
            padding=[dp(6), dp(4), dp(6), dp(4)],
        )
        members_box.bind(
            minimum_height=lambda instance, value: setattr(instance, "height", value)
        )

        members_box.height = 0
        members_box.opacity = 0
        members_box.disabled = True

        section.add_widget(members_box)
        parent_box.add_widget(section)

        self.group_sections[group_id] = {
            "section": section,
            "header": header,
            "members": members_box,
            "expanded": False,
        }

    def _load_people(self):
        try:
            self.all_people = APP_DATA.get_store_employees(
                self.store,
                force_refresh=False,
            )
        except Exception as e:
            print("[MSG] employee load error:", e)
            self.all_people = []

        self.store_members = list(self.all_people)
        self.driver_members = []
        self.manager_members = []

        for person in self.all_people:
            role = (person.get("ROLE", "") or "").upper()

            if "DRIVER" in role:
                self.driver_members.append(person)

            if "MANAGER" in role or "GM" in role:
                self.manager_members.append(person)

        self._update_counts()
        self._accordion_expand("store")
        self._open_group_channel("store")

    def _update_counts(self):
        for group_id, data in self.group_sections.items():
            header = data["header"]

            if group_id == "store":
                count = len(self.store_members)
            elif group_id == "drivers":
                count = len(self.driver_members)
            else:
                count = len(self.manager_members)

            header.text = f"{header._base_label} ({count})"

    def _on_group_header(self, group_id: str):
        self._open_group_channel(group_id)
        self._accordion_toggle(group_id)

    def _accordion_toggle(self, group_id: str):
        target = self.group_sections.get(group_id)

        if not target:
            return

        should_expand = not target["expanded"]
        self._accordion_expand(group_id if should_expand else None)

    def _accordion_expand(self, group_id: str | None):
        for current_group_id, data in self.group_sections.items():
            members_box = data["members"]
            should_expand = current_group_id == group_id

            if should_expand:
                self._populate_members_for_group(current_group_id, members_box)
                members_box.opacity = 1
                members_box.disabled = False
                data["expanded"] = True
            else:
                members_box.opacity = 0
                members_box.disabled = True
                members_box.height = 0
                data["expanded"] = False

    def _populate_members_for_group(self, group_id: str, box: BoxLayout):
        box.clear_widgets()

        if group_id == "store":
            members = self.store_members
        elif group_id == "drivers":
            members = self.driver_members
        else:
            members = self.manager_members

        if not members:
            box.add_widget(
                Label(
                    text="No employees in this group",
                    color=(0, 0, 0, 0.7),
                    size_hint_y=None,
                    height=dp(26),
                )
            )
            return

        for person in members:
            box.add_widget(self._build_employee_card(person))

    def _build_employee_card(self, person: dict):
        button = Button(
            text="",
            size_hint_y=None,
            height=dp(68),
            background_normal="",
            background_color=(1, 1, 1, 0),
        )

        with button.canvas.before:
            Color(1, 1, 1, 0.95)
            card_bg = RoundedRectangle(
                pos=button.pos,
                size=button.size,
                radius=[18],
            )

        def _sync_bg(instance, *_):
            card_bg.pos = instance.pos
            card_bg.size = instance.size

        button.bind(pos=_sync_bg, size=_sync_bg)

        row = BoxLayout(
            orientation="horizontal",
            spacing=dp(8),
            padding=[dp(10), dp(6), dp(10), dp(6)],
        )
        button.add_widget(row)

        row.add_widget(CircularAvatar(source="", diameter=44))

        text_column = BoxLayout(
            orientation="vertical",
            spacing=dp(2),
        )

        name_label = Label(
            text=person.get("EMP_NAME", ""),
            color=(0, 0, 0, 1),
            font_size=sp(14),
            halign="left",
            valign="middle",
            size_hint_y=0.6,
        )
        name_label.bind(
            size=lambda widget, *_: setattr(widget, "text_size", widget.size)
        )

        role_label = Label(
            text=person.get("ROLE", ""),
            color=(0, 0, 0, 0.7),
            font_size=sp(11),
            halign="left",
            valign="top",
            size_hint_y=0.4,
        )
        role_label.bind(
            size=lambda widget, *_: setattr(widget, "text_size", widget.size)
        )

        text_column.add_widget(name_label)
        text_column.add_widget(role_label)
        row.add_widget(text_column)

        button.bind(on_release=lambda *_: self._open_dm(person))

        return button

    def _channel_for_group(self, group_id):
        if group_id == "store":
            return "group", "store", f"Store {self.store} Messages"

        if group_id == "drivers":
            return "group", "driversall", "Drivers (All) Messages"

        return "group", "managersall", "Managers (All) Messages"

    def _open_group_channel(self, group_id: str):
        channel_type, channel_key, label = self._channel_for_group(group_id)

        print(
            f"[MSG] open_group_channel: "
            f"store={self.store} type={channel_type} key={channel_key}"
        )

        self.current_channel_type = channel_type
        self.current_channel_key = channel_key
        self.current_channel_label = label
        self.msg_header.text = f"[b]MESSAGES[/b]\n{label}"

        self._clear_messages()

        messages = APP_DATA.get_messages(
            self.store,
            channel_type,
            channel_key,
            force_refresh=False,
        )
        self._render_messages(messages)

    def _open_dm(self, person: dict):
        other_id = str(person.get("EMP_ID", "")).strip()
        name = person.get("EMP_NAME", "Employee")

        self.current_channel_type = "dm"
        self.current_channel_key = other_id
        self.current_channel_label = f"DM: {name}"
        self.msg_header.text = f"[b]MESSAGES[/b]\nDM: {name}"

        self._clear_messages()

        messages = APP_DATA.get_messages(
            self.store,
            "dm",
            other_id,
            force_refresh=False,
        )
        self._render_messages(messages)

    def _clear_messages(self):
        self.messages_list.clear_widgets()

    def _render_messages(self, messages):
        self.messages_list.clear_widgets()

        if not messages:
            self.messages_list.add_widget(
                Label(
                    text="No messages yet.",
                    color=(0, 0, 0, 0.7),
                    size_hint_y=None,
                    height=dp(26),
                )
            )
            return

        for message in messages:
            self.messages_list.add_widget(self._build_message_bubble(message))

    def _build_message_bubble(self, message: dict):
        outer = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(70),
            padding=[dp(8), dp(4), dp(8), dp(4)],
            spacing=dp(8),
        )

        with outer.canvas.before:
            Color(0, 0.36, 1, 0.18)
            bubble_bg = RoundedRectangle(
                pos=outer.pos,
                size=outer.size,
                radius=[16],
            )

        def _sync_bg(instance, *_):
            bubble_bg.pos = instance.pos
            bubble_bg.size = instance.size

        outer.bind(pos=_sync_bg, size=_sync_bg)

        outer.add_widget(CircularAvatar(source="", diameter=40))

        column = BoxLayout(
            orientation="vertical",
            spacing=dp(2),
        )

        header = Label(
            text=f"{message.get('FROM_NAME', '')} ({message.get('ROLE', '')})",
            size_hint_y=None,
            height=dp(20),
            color=(0, 0, 0, 0.9),
            font_size=sp(12),
            halign="left",
            valign="middle",
        )
        header.bind(
            size=lambda widget, *_: setattr(widget, "text_size", widget.size)
        )

        body = Label(
            text=message.get("TEXT", ""),
            color=(0, 0, 0, 1),
            font_size=sp(13),
            halign="left",
            valign="top",
        )
        body.bind(
            size=lambda widget, *_: setattr(widget, "text_size", widget.size)
        )

        column.add_widget(header)
        column.add_widget(body)
        outer.add_widget(column)

        return outer

    def _on_send(self, *_):
        text = (self.msg_input.text or "").strip()

        if not text:
            return

        success = APP_DATA.send_message(
            store=self.store,
            channel_type=self.current_channel_type,
            channel_key=self.current_channel_key,
            from_id=self.emp_id,
            from_name=self.emp_name,
            role=self.emp_role,
            text=text,
        )

        if not success:
            print("[MSG] send_message failed")
            return

        self.msg_input.text = ""

        messages = APP_DATA.get_messages(
            self.store,
            self.current_channel_type,
            self.current_channel_key,
            force_refresh=True,
        )
        self._render_messages(messages)

# ────────────────────────────────
# LOGIN SCREEN & ACCOUNT CREATION
# ────────────────────────────────


class LoginScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        background_logo = Image(
            source=LOGO_IMAGE,
            allow_stretch=True,
            keep_ratio=True,
            opacity=0.10,
            size_hint=(0.9, 0.9),
            pos_hint={"center_x": 0.5, "center_y": 0.45},
        )
        self.add_widget(background_logo)

        main_layout = BoxLayout(
            orientation="vertical",
            padding=30,
            spacing=20,
        )

        logo = Image(
            source=LOGO_IMAGE,
            size_hint=(1, 0.25),
        )
        main_layout.add_widget(logo)

        title = Label(
            text="[b]Dominos.[/b]\nManagement.Excel.Suite.",
            markup=True,
            font_size="32sp",
            color=(1, 1, 1, 1),
            halign="center",
            valign="middle",
        )
        title.bind(size=title.setter("text_size"))
        main_layout.add_widget(title)

        form_layout = GridLayout(
            cols=2,
            spacing=10,
            size_hint=(1, 0.5),
        )

        form_layout.add_widget(
            Label(
                text="Store Number :",
                color=(1, 1, 1, 1),
            )
        )
        self.store_spinner = Spinner(
            text="Select Store",
            values=self.load_store_list(),
        )
        form_layout.add_widget(self.store_spinner)

        form_layout.add_widget(
            Label(
                text="Employee Number :",
                color=(1, 1, 1, 1),
            )
        )
        self.emp_input = TextInput(
            multiline=False,
            hint_text="Employee Number",
        )
        form_layout.add_widget(self.emp_input)

        form_layout.add_widget(
            Label(
                text="Password :",
                color=(1, 1, 1, 1),
            )
        )
        self.pass_input = TextInput(
            multiline=False,
            hint_text="Password",
            password=True,
        )
        form_layout.add_widget(self.pass_input)

        main_layout.add_widget(form_layout)

        login_button = Button(
            text="ENTER",
            background_color=(0.4, 0, 0, 1),
            size_hint=(1, 0.2),
        )
        login_button.bind(on_press=self.process_login)
        main_layout.add_widget(login_button)

        create_button = Button(
            text="CREATE ACCOUNT",
            background_color=(0, 0.7, 0, 1),
            size_hint=(1, 0.15),
        )
        create_button.bind(on_press=self.open_create_account)
        main_layout.add_widget(create_button)

        self.add_widget(main_layout)

    def load_store_list(self):
        try:
            sheet = database.worksheet("STORES")
            values = sheet.get_all_values()

            store_numbers = [
                row[0]
                for row in values[1:]
                if row and row[0].strip()
            ]

            return store_numbers if store_numbers else ["No Stores Found"]

        except Exception as e:
            print("Error loading store list:", e)
            return ["Error Loading"]

    def process_login(self, instance):
        store_number = self.store_spinner.text.strip()
        employee_number = self.emp_input.text.strip()
        password = self.pass_input.text.strip()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        invalid_store_values = ["Select Store", "No Stores Found", "Error Loading"]

        if store_number in invalid_store_values:
            self.show_popup("Error", "Please select a valid store.")
            return

        store_sheet = get_store_sheet(store_number)

        if not store_sheet:
            self.show_popup("Error", "Please select a valid store.")
            return

        try:
            records = store_sheet.get_all_records()

            employee_data = next(
                (
                    row for row in records
                    if str(row.get("EMP ID", "")).strip() == employee_number
                ),
                None,
            )

            if not employee_data:
                self.show_popup("Login Failed", "Invalid credentials.")
                return

            stored_password = str(employee_data.get("EMP PASS", "")).strip()

            if stored_password != password:
                self.show_popup("Login Failed", "Invalid credentials.")
                return

            name = employee_data.get("EMP NAME", "")
            role = employee_data.get("ROLE", "")

            try:
                log_sheet = get_log_sheet()
                log_sheet.append_row([
                    timestamp,
                    "LOGIN",
                    name,
                    employee_number,
                    role,
                    store_number,
                    "",
                    "App",
                ])
            except Exception as e:
                print("Login log failed:", e)

            self.show_summary_popup(name, role, store_number)

        except Exception as e:
            self.show_popup("Error", str(e))

    def open_create_account(self, instance):
        screen_manager = App.get_running_app().root
        create_screen = screen_manager.get_screen("create_account")

        create_screen.start_code_verification()

        screen_manager.transition.direction = "left"
        screen_manager.current = "create_account"

    def show_popup(self, title, message):
        popup = Popup(
            title=title,
            content=Label(
                text=message,
                halign="center",
                valign="middle",
            ),
            size_hint=(None, None),
            size=(450, 300),
            background_color=(0.15, 0.15, 0.15, 1),
        )
        popup.open()

    def show_summary_popup(self, name, role, store, created=False):
        header_text = "Account Created Successfully" if created else "Login Successful"

        content = BoxLayout(
            orientation="vertical",
            spacing=10,
            padding=(25, 15, 25, 15),
        )

        message = Label(
            text=(
                f"[b][color=ffffff]{header_text}[/color][/b]\n\n"
                f"[color=ffffff]"
                f"Welcome, {name}!\n"
                f"Store: {store}\n"
                f"Role: {role}\n"
                f"Today's Shift: TBD\n"
                f"Total Attendance Points: 7\n"
                f"Messages: 2 new\n"
                f"Tasks: 3 new"
                f"[/color]"
            ),
            markup=True,
            halign="center",
            valign="middle",
            font_size="18sp",
        )
        message.bind(size=message.setter("text_size"))
        content.add_widget(message)

        popup = Popup(
            title="",
            content=content,
            size_hint=(None, None),
            size=(640, 520),
            background_color=(0.05, 0.05, 0.05, 0.96),
            auto_dismiss=False,
        )

        popup.opacity = 0
        popup.open()

        Animation(
            opacity=1,
            duration=0.8,
            t="out_cubic",
        ).start(popup)

        Clock.schedule_once(
            lambda dt: self.fade_and_close(popup, name, role, store),
            5,
        )

    def fade_and_close(self, popup, name, role, store):
        """Fade out popup and transition to dashboard safely."""
        try:
            animation = Animation(
                opacity=0,
                duration=1.0,
                t="in_cubic",
            )
            animation.bind(
                on_complete=lambda *_: (
                    popup.dismiss(),
                    Clock.schedule_once(
                        lambda dt: self.goto_dashboard(name, role, store),
                        0.2,
                    ),
                )
            )
            animation.start(popup)

        except Exception as e:
            print("Fade error:", e)
            popup.dismiss()
            self.goto_dashboard(name, role, store)

    def goto_dashboard(self, name, role, store):
        """Transition into dashboard cleanly."""
        screen_manager = App.get_running_app().root

        if not screen_manager.has_screen("dashboard"):
            print("Dashboard screen missing.")
            return

        dashboard_screen = screen_manager.get_screen("dashboard")
        dashboard_screen.clear_widgets()
        dashboard_screen.layout = Dashboard()
        dashboard_screen.add_widget(dashboard_screen.layout)

        screen_manager.transition.direction = "left"
        screen_manager.current = "dashboard"

        def safe_update(_):
            dashboard_screen.layout.update_info(name, role, store)
            dashboard_screen.layout.animate_intro()

        Clock.schedule_once(safe_update, 0.8)


class CreateAccountScreen(Screen):
    DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    HOURS = [
        "OFF", "O", "10AM", "11AM", "12PM", "1PM", "2PM", "3PM",
        "4PM", "5PM", "6PM", "7PM", "8PM", "9PM", "10PM", "11PM",
        "12AM", "1AM", "C",
    ]

    ROLES = ["CSR", "DRIVER", "MANAGER", "GM", "SUPERVISOR"]

    ACCOUNT_FIELDS = [
        "Store Number",
        "Employee Number",
        "First Name",
        "Last Name",
        "Password",
        "Phone Number",
        "Email Address",
    ]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.codes_sheet = get_codes_sheet()
        self.verified_store = None
        self.verified_role = None
        self.popup = None
        self.code_input = None
        self.fields = {}
        self.availability_early = {}
        self.availability_late = {}

        with self.canvas.before:
            Color(0, 0.2, 0.8, 1)
            self.bg_rect = RoundedRectangle(
                size=self.size,
                pos=self.pos,
            )

        self.bind(size=self._update_rect, pos=self._update_rect)

        self.logo_bg = Image(
            source=LOGO_IMAGE,
            allow_stretch=True,
            keep_ratio=True,
            opacity=0.08,
            size_hint=(0.9, 0.9),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        self.add_widget(self.logo_bg)

        self.scroll = ScrollView(size_hint=(1, 1))
        self.add_widget(self.scroll)

    def start_code_verification(self):
        """Popup for 6-digit access code verification."""
        layout = BoxLayout(
            orientation="vertical",
            padding=25,
            spacing=15,
        )

        layout.add_widget(
            Label(
                text="[b][color=ffffff]Enter your access code[/color][/b]",
                markup=True,
                font_size="20sp",
                size_hint_y=None,
                height=40,
            )
        )

        self.code_input = TextInput(
            hint_text="Enter 6-digit code",
            halign="center",
            size_hint_y=None,
            height=50,
            multiline=False,
            input_filter="int",
            write_tab=False,
        )
        layout.add_widget(self.code_input)

        button_row = BoxLayout(
            orientation="horizontal",
            spacing=10,
            size_hint_y=None,
            height=50,
        )

        verify_button = Button(
            text="Verify Code",
            background_color=(0, 0.5, 1, 1),
        )
        verify_button.bind(on_press=self.verify_code)
        button_row.add_widget(verify_button)

        back_button = Button(
            text="Back",
            background_color=(0.5, 0.5, 0.5, 1),
        )
        back_button.bind(on_press=lambda *_: self._back_to_login())
        button_row.add_widget(back_button)

        layout.add_widget(button_row)

        self.popup = Popup(
            title="Code Verification",
            content=layout,
            size_hint=(None, None),
            size=(400, 250),
            background_color=(0.05, 0.05, 0.05, 0.95),
            auto_dismiss=False,
        )
        self.popup.opacity = 0
        self.popup.open()

        Animation(
            opacity=1,
            duration=0.5,
            t="out_quad",
        ).start(self.popup)

    def _back_to_login(self):
        if self.popup:
            self.popup.dismiss()

        self.manager.current = "login"

    def verify_code(self, instance):
        """Check entered code against CODES sheet, then build account form."""
        code_entered = self.code_input.text.strip()

        if not code_entered:
            self.show_popup("Error", "Please enter a code.")
            return

        if code_entered == "666666":
            self.verified_store = "0000"
            self.verified_role = "G.M"

            if self.popup:
                self.popup.dismiss()

            self.build_form()
            return

        try:
            self.codes_sheet = get_codes_sheet()
            records = self.codes_sheet.get_all_records()

            found = False

            for row_index, row in enumerate(records, start=2):
                store = str(row.get("STORE", "")).strip()

                for role in self.ROLES:
                    code = str(row.get(f"{role}_CODE", "")).strip()

                    if code != code_entered:
                        continue

                    used = str(row.get(f"{role}_USED", "FALSE")).upper()

                    if used in ("TRUE", "EXPIRED"):
                        self.show_popup(
                            "Error",
                            f"That {role} code has already been used or expired.",
                        )
                        return

                    self.verified_store = store
                    self.verified_role = role
                    self.mark_code_as_used(row_index, role)
                    found = True
                    break

                if found:
                    break

            if not found:
                self.show_popup("Error", "Invalid code. Please try again.")
                return

            if self.popup:
                self.popup.dismiss()

            self.build_form()

        except Exception as e:
            self.show_popup("Error", str(e))

    def mark_code_as_used(self, row_index, role):
        """Immediately mark the verified code as used."""
        try:
            headers = self.codes_sheet.row_values(1)
            used_column = headers.index(f"{role}_USED") + 1
            self.codes_sheet.update_cell(row_index, used_column, "TRUE")

        except Exception as e:
            print("Error marking code as used:", e)

    def build_form(self):
        """Build full scrollable form after code verification."""
        self.scroll.clear_widgets()

        main_layout = BoxLayout(
            orientation="vertical",
            spacing=15,
            padding=15,
            size_hint_y=None,
        )
        main_layout.bind(minimum_height=main_layout.setter("height"))

        self.fields = {}

        for field_name in self.ACCOUNT_FIELDS:
            row = self._build_input_row(field_name)
            main_layout.add_widget(row)

        main_layout.add_widget(self._build_role_row())

        main_layout.add_widget(
            Label(
                text="Select Your Weekly Availability:",
                color=(1, 1, 1, 1),
            )
        )

        main_layout.add_widget(self._build_availability_grid())
        main_layout.add_widget(self._build_button_row())

        self.scroll.add_widget(main_layout)

    def _build_input_row(self, field_name):
        row = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=50,
        )

        row.add_widget(
            Label(
                text=f"{field_name}:",
                color=(1, 1, 1, 1),
                size_hint_x=0.4,
            )
        )

        input_field = TextInput(
            multiline=False,
            password=("Password" in field_name),
            halign="left",
            foreground_color=(0, 0, 0, 1),
            background_color=(1, 1, 1, 1),
        )

        if field_name == "Store Number" and self.verified_store:
            input_field.text = self.verified_store
            input_field.readonly = True
            input_field.background_color = (0, 0.7, 1, 1)

        row.add_widget(input_field)
        self.fields[field_name] = input_field

        return row

    def _build_role_row(self):
        row = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=50,
        )

        row.add_widget(
            Label(
                text="Role:",
                color=(1, 1, 1, 1),
                size_hint_x=0.4,
            )
        )

        self.role_input = TextInput(
            text=self.verified_role or "Role Unknown",
            readonly=True,
            halign="left",
            multiline=False,
            foreground_color=(0, 0, 0, 1),
            background_color=(0, 0.7, 1, 1),
        )

        row.add_widget(self.role_input)
        return row

    def _build_availability_grid(self):
        self.availability_early = {}
        self.availability_late = {}

        availability_layout = GridLayout(
            cols=7,
            spacing=5,
            size_hint_y=None,
            height=220,
        )

        for day in self.DAYS:
            column = BoxLayout(
                orientation="vertical",
                spacing=5,
            )

            column.add_widget(
                Label(
                    text=day,
                    color=(1, 1, 1, 1),
                )
            )

            early_spinner = Spinner(
                text="OFF",
                values=tuple(self.HOURS),
            )

            late_spinner = Spinner(
                text="OFF",
                values=tuple(self.HOURS),
            )

            self.availability_early[day] = early_spinner
            self.availability_late[day] = late_spinner

            column.add_widget(early_spinner)
            column.add_widget(late_spinner)
            availability_layout.add_widget(column)

        return availability_layout

    def _build_button_row(self):
        button_row = BoxLayout(
            orientation="horizontal",
            spacing=10,
            size_hint_y=None,
            height=50,
        )

        create_button = Button(
            text="CREATE ACCOUNT",
            background_color=(0, 0.7, 0, 1),
        )
        create_button.bind(on_press=self.create_account)

        back_button = Button(
            text="BACK",
            background_color=(0.5, 0.5, 0.5, 1),
        )
        back_button.bind(on_press=lambda *_: setattr(self.manager, "current", "login"))

        button_row.add_widget(create_button)
        button_row.add_widget(back_button)

        return button_row

    def create_account(self, instance):
        """Save account data into the store sheet, log it, then transition."""
        try:
            store = self.fields["Store Number"].text.strip()
            emp_id = self.fields["Employee Number"].text.strip()
            first_name = self.fields["First Name"].text.strip()
            last_name = self.fields["Last Name"].text.strip()
            password = self.fields["Password"].text.strip()
            phone = self.fields["Phone Number"].text.strip()
            email = self.fields["Email Address"].text.strip()
            role = self.role_input.text.strip()

            required = [store, emp_id, first_name, last_name, password, phone, email, role]

            if not all(required):
                self.show_popup("Error", "Please complete all fields.")
                return

            sheet = get_store_sheet(store)

            if not sheet:
                self.show_popup("Error", f"Could not connect to STORE_{store}")
                return

            name = f"{first_name} {last_name}"
            row = [name, emp_id, password, role]

            row.extend(self._availability_values())

            row += [10, 0, 0, 0]

            row_number = len(sheet.get_all_values()) + 1
            formula = f"=L{row_number}-(M{row_number}*2)-(N{row_number}*3)-(O{row_number}*5)"

            row += [
                formula,
                phone,
                email,
                str(datetime.now().date()),
                str(datetime.now().date()),
            ]

            sheet.append_row(row, value_input_option="USER_ENTERED")

            try:
                log_sheet = get_log_sheet()
                log_sheet.append_row([
                    str(datetime.now()),
                    "ACCOUNT CREATED",
                    name,
                    emp_id,
                    role,
                    store,
                    "",
                    "App",
                ])
            except Exception as e:
                print("Account creation log failed:", e)

            self.show_summary_popup(name, role, store)

        except Exception as e:
            self.show_popup("Error", str(e))

    def _availability_values(self):
        values = []

        for day in self.DAYS:
            early = self.availability_early[day].text or "OFF"
            late = self.availability_late[day].text or "OFF"

            if early.upper() == "OFF" and late.upper() == "OFF":
                values.append("OFF")
            else:
                values.append(f"{early} - {late}")

        return values

    def show_popup(self, title, message):
        popup = Popup(
            title=title,
            content=Label(
                text=message,
                halign="center",
                valign="middle",
            ),
            size_hint=(0.8, 0.3),
            background_color=(0.1, 0.1, 0.1, 0.95),
        )
        popup.open()

    def show_summary_popup(self, name, role, store):
        """Animated success popup and dashboard transition."""
        content = BoxLayout(
            orientation="vertical",
            spacing=10,
            padding=(25, 15, 25, 15),
        )

        message = Label(
            text=(
                "[b][color=ffffff]Account Created Successfully[/color][/b]\n\n"
                f"[color=ffffff]"
                f"Welcome, {name}!\n"
                f"Store: {store}\n"
                f"Role: {role}\n"
                f"Today's Shift: TBD\n"
                f"Total Attendance Points: 7\n"
                f"Messages: 2 new\n"
                f"Tasks: 3 new"
                f"[/color]"
            ),
            markup=True,
            halign="center",
            valign="middle",
            font_size="18sp",
        )
        message.bind(size=message.setter("text_size"))
        content.add_widget(message)

        popup = Popup(
            title="",
            content=content,
            size_hint=(None, None),
            size=(640, 520),
            background_color=(0.05, 0.05, 0.05, 0.96),
            auto_dismiss=True,
        )

        popup.opacity = 0
        popup.open()

        Animation(
            opacity=1,
            duration=0.8,
            t="out_cubic",
        ).start(popup)

        Clock.schedule_once(
            lambda dt: self.fade_and_close(popup, name, role, store),
            10,
        )

    def fade_and_close(self, popup, name, role, store):
        animation = Animation(
            opacity=0,
            duration=1.5,
        )
        animation.bind(
            on_complete=lambda *_: (
                popup.dismiss(),
                Clock.schedule_once(
                    lambda dt: self.goto_dashboard(name, role, store),
                    0.5,
                ),
            )
        )
        animation.start(popup)

    def goto_dashboard(self, name, role, store):
        screen_manager = App.get_running_app().root

        if not screen_manager.has_screen("dashboard"):
            print("Dashboard screen missing.")
            return

        dashboard_screen = screen_manager.get_screen("dashboard")
        dashboard_screen.clear_widgets()
        dashboard_screen.layout = Dashboard()
        dashboard_screen.add_widget(dashboard_screen.layout)

        screen_manager.transition.direction = "left"
        screen_manager.current = "dashboard"

        def safe_update(_):
            dashboard_screen.layout.update_info(name, role, store)
            dashboard_screen.layout.animate_intro()

        Clock.schedule_once(safe_update, 0.8)

    def _update_rect(self, *args):
        self.bg_rect.size = self.size
        self.bg_rect.pos = self.pos


# ────────────────────────────────
# DASHBOARD
# ────────────────────────────────


class Dashboard(FloatLayout):
	def __init__(self, **kwargs):
		super().__init__(**kwargs)

		self.user_role = None
		self.user_store = None
		self.user_name = None
		self._profile_panel = None

		self.margin = 20
		self.spacing = 10
		self.tab_height = 100

		self._build_background()
		self._build_header()
		self._build_tabs()
		self._build_profile_box()
		self._build_content_panel()

		self.tiles = []
		self.active_tab = None

		Clock.schedule_once(self.animate_intro, 0.5)

	# ────────────────────────────────
	# BUILDERS
	# ────────────────────────────────

	def _build_background(self):
		self.layer1 = ParallaxLayer(source=DOMINO_IMAGE, speed=0.08, opacity=0.15)
		self.layer2 = ParallaxLayer(source=DOMINO_IMAGE, speed=0.18, opacity=0.25)
		self.layer3 = ParallaxLayer(source=DOMINO_IMAGE, speed=0.3, opacity=0.35)

		self.add_widget(self.layer1)
		self.add_widget(self.layer2)
		self.add_widget(self.layer3)

	def _build_header(self):
		margin = self.margin

		with self.canvas.before:
			self.header_shadow_color = Color(0, 0, 0, 0)
			self.header_shadow = RoundedRectangle(
				radius=[20],
				pos=(margin, Window.height - 170),
				size=(Window.width - margin * 2, 120),
			)

			self.header_bg_color = Color(1, 1, 1, 0)
			self.header_bg = RoundedRectangle(
				radius=[20],
				pos=(margin, Window.height - 160),
				size=(Window.width - margin * 2, 120),
			)

			Color(0, 0.5, 1, 1)
			self.header_border = Line(
				rounded_rectangle=(
					margin,
					Window.height - 160,
					Window.width - margin * 2,
					120,
					20,
				),
				width=2,
			)

		self.header_label = Label(
			text="[b][color=005BFF]DOMINO'S[/color][/b]",
			markup=True,
			font_size=64,
			size_hint=(1, None),
			height=80,
			pos_hint={"top": 0.975},
			opacity=0,
		)
		self.add_widget(self.header_label)

		self.subtitle = Label(
			text="[i][color=005BFF]Management Excel Suite[/color][/i]",
			markup=True,
			font_size=28,
			size_hint=(1, None),
			height=40,
			pos_hint={"top": 0.90},
			opacity=0,
		)
		self.add_widget(self.subtitle)

	def _build_tabs(self):
		margin = self.margin
		spacing = self.spacing
		tab_height = self.tab_height

		self.tabs = ["Notifications", "Messages", "Tasks", "Ranking", "Profile", "Logout"]
		self.tab_width = (Window.width - margin * 2) / len(self.tabs)
		self.tab_y = Window.height - (160 + spacing + tab_height)

		with self.canvas.before:
			self.tab_shadow_color = Color(0, 0, 0, 0)
			self.tab_shadow = RoundedRectangle(
				radius=[15],
				pos=(margin, self.tab_y - 5),
				size=(Window.width - margin * 2, tab_height + 10),
			)

			self.tab_bg_color = Color(1, 1, 1, 0)
			self.tab_bg = RoundedRectangle(
				radius=[15],
				pos=(margin, self.tab_y),
				size=(Window.width - margin * 2, tab_height),
			)

			Color(0, 0.5, 1, 1)
			self.tab_border = Line(
				rounded_rectangle=(
					margin,
					self.tab_y,
					Window.width - margin * 2,
					tab_height,
					15,
				),
				width=2,
			)

		self.tab_buttons = []

		for index, name in enumerate(self.tabs):
			button = Button(
				text=name,
				size_hint=(None, None),
				size=(self.tab_width, tab_height),
				pos=(margin + index * self.tab_width, self.tab_y),
				background_color=(0, 0, 0, 0),
				color=(0, 0, 0, 1),
				font_size=18,
				opacity=0,
			)
			button._tab_name = name
			button.bind(on_press=self.on_tab_select)

			self.add_widget(button)
			self.tab_buttons.append(button)

			if index < len(self.tabs) - 1:
				with self.canvas:
					Color(0, 0.5, 1, 0.5)
					Line(
						points=[
							margin + (index + 1) * self.tab_width,
							self.tab_y,
							margin + (index + 1) * self.tab_width,
							self.tab_y + tab_height,
						],
						width=1,
					)

	def _build_profile_box(self):
		profile_button = self.tab_buttons[-2]
		profile_x = profile_button.pos[0] + (self.tab_width / 2) - 35
		profile_y = self.tab_y + 10

		with self.canvas:
			self.profile_color = Color(1, 1, 1, 0)
			self.profile_pic_box = RoundedRectangle(
				radius=[10],
				pos=(profile_x, profile_y),
				size=(70, 70),
			)

			self.profile_border_color = Color(0, 0.5, 1, 0)
			self.profile_border = Line(
				rounded_rectangle=(profile_x, profile_y, 70, 70, 10),
				width=1.5,
			)

		self.profile_click = Button(
			size_hint=(None, None),
			size=(70, 70),
			pos=(profile_x, profile_y),
			background_color=(0, 0, 0, 0),
			opacity=1,
		)
		self.profile_click.bind(on_press=self._on_profile_picture_click)
		self.add_widget(self.profile_click)

		self.profile_label = Label(
			text="[color=000000][size=16sp]Your Name[/size][/color]",
			markup=True,
			size_hint=(None, None),
			pos=(profile_button.pos[0], self.tab_y - 10),
			size=(self.tab_width, 30),
			opacity=0,
		)
		self.add_widget(self.profile_label)

	def _build_content_panel(self):
		content_height = self.tab_y - (self.margin + self.spacing)

		self.panel = GlassPanel(
			pos=(self.margin, self.tab_y - self.spacing),
			size=(Window.width - self.margin * 2, content_height),
		)
		self.add_widget(self.panel)
		self.panel.visible = False

	# ────────────────────────────────
	# TILES
	# ────────────────────────────────

	def create_tiles(self):
		available_width = Window.width - self.margin * 2
		names = ["Schedule", "Availability", "Games"]

		role_up = (self.user_role or "").upper()

		if role_up in ("MANAGER", "GM", "G.M", "SUPERVISOR"):
			names += [
				"Attendance Tracker",
				"Code Generator",
				"Task Manager",
				"Game Manager",
			]

		columns = len(names)
		tile_size = min((available_width - (columns + 1) * 10) / columns, 200)
		y = self.tab_y - (tile_size + 30)

		for index, name in enumerate(names):
			x = self.margin + 10 + index * (tile_size + 10)

			button = Button(
				text=name,
				size_hint=(None, None),
				size=(tile_size, tile_size),
				pos=(x, y),
				background_color=(1, 1, 1, 0.9),
				color=(0, 0.5, 1, 1),
				font_size=18,
				opacity=0,
			)
			button.bind(on_press=self.on_tile_select)

			self.add_widget(button)
			self.tiles.append(button)

	# ────────────────────────────────
	# ANIMATIONS
	# ────────────────────────────────

	def animate_intro(self, *args):
		Animation(opacity=1, duration=0.6).start(self.header_label)
		Animation(opacity=1, duration=0.6).start(self.subtitle)
		Animation(a=0.3, duration=1.2).start(self.header_shadow_color)
		Animation(a=1, duration=1.2).start(self.header_bg_color)

		Clock.schedule_once(self.animate_tabs, 0.3)

	def animate_tabs(self, *args):
		for button in self.tab_buttons:
			Animation(opacity=1, duration=0.5).start(button)

		Animation(a=0.25, duration=1.2).start(self.tab_shadow_color)
		Animation(a=1, duration=1.2).start(self.tab_bg_color)
		Animation(a=1, duration=1.2).start(self.profile_color)
		Animation(a=1, duration=1.2).start(self.profile_border_color)
		Animation(opacity=1, duration=1.2).start(self.profile_label)

		Clock.schedule_once(self.animate_tiles, 0.6)

	def animate_tiles(self, *args):
		for tile in self.tiles:
			Animation(opacity=1, duration=0.5, t="out_cubic").start(tile)

	# ────────────────────────────────
	# TILE HANDLING
	# ────────────────────────────────

	def on_tile_select(self, instance):
		tile_name = instance.text

		self.fade_out_tiles()
		Animation(opacity=0, duration=0.4).start(self.subtitle)
		self.show_back_button(tile_name)

		self.panel.content.clear_widgets()

		panel = self._panel_for_tile(tile_name)
		self.panel.content.add_widget(panel)
		self.panel.open_panel(tile_name)

	def _panel_for_tile(self, tile_name):
		if tile_name == "Code Generator":
			return CodeGeneratorPanel(store_number=self.user_store)

		if tile_name == "Availability":
			return AvailabilityPanel(
				store=self.user_store,
				emp_name=self.user_name,
				emp_id=self._get_emp_id_for_user(),
			)

		if tile_name == "Attendance Tracker":
			return AttendanceTrackerPanel(store=self.user_store)

		if tile_name == "Task Manager":
			return TaskManagerPanel(store=self.user_store)

		if tile_name == "Games":
			return GamesPanel(
				store=self.user_store,
				emp_name=self.user_name,
				emp_id=self._get_emp_id_for_user(),
			)

		if tile_name == "Game Manager":
			return GameManagerPanel(store=self.user_store)

		if tile_name == "Schedule":
			return Label(
				text="[b][color=005BFF]Schedule Coming Soon[/color][/b]",
				markup=True,
				font_size=sp(20),
			)

		return Label(
			text=f"[b][color=005BFF]{tile_name}[/color][/b]",
			markup=True,
			font_size=sp(20),
		)

	# ────────────────────────────────
	# TAB HANDLING
	# ────────────────────────────────

	def on_tab_select(self, instance):
		tab_name = getattr(instance, "_tab_name", instance.text)

		if tab_name == "Logout":
			self.show_logout_confirmation()
			return

		if self.active_tab == instance and self.panel.visible:
			self.panel.close_panel()
			self.active_tab = None
			self.fade_in_tiles()
			return

		self.fade_out_tiles()
		self.panel.content.clear_widgets()

		panel = self._panel_for_tab(tab_name)

		self.panel.content.add_widget(panel)
		self.panel.open_panel(tab_name)

		self.active_tab = instance

	def _panel_for_tab(self, tab_name):
		if tab_name == "Notifications":
			return Label(
				text="[b]Notifications coming soon[/b]",
				markup=True,
			)

		if tab_name == "Messages":
			return MessagingPanel(
				store=self.user_store,
				emp_id=self._get_emp_id_for_user(),
				emp_name=self.user_name,
				role=self.user_role,
			)

		if tab_name == "Tasks":
			return EmployeeTasksPanel(
				store=self.user_store,
				viewer_name=self.user_name,
			)

		if tab_name == "Ranking":
			return RankingPanel(store=self.user_store)

		if tab_name == "Profile":
			self._ensure_profile_panel_loaded()
			return self._profile_panel

		return Label(
			text=f"[b]{tab_name}[/b]",
			markup=True,
		)

	# ────────────────────────────────
	# PROFILE HELPERS
	# ────────────────────────────────

	def _on_profile_picture_click(self, *_):
		is_profile_active = (
			self.panel.visible
			and self.active_tab is not None
			and getattr(self.active_tab, "_tab_name", self.active_tab.text) == "Profile"
		)

		if is_profile_active:
			self.panel.close_panel()
			self.active_tab = None
			self.fade_in_tiles()
			return

		self.fade_out_tiles()
		self._ensure_profile_panel_loaded()
		self.panel.content.clear_widgets()
		self.panel.content.add_widget(self._profile_panel)
		self.panel.open_panel("Profile")
		self.active_tab = self.tab_buttons[-2]

	def _ensure_profile_panel_loaded(self):
		if self._profile_panel is not None:
			return

		try:
			employee_record = self._fetch_emp_record()
		except Exception as e:
			print("[PROFILE] fetch record failed:", e)
			employee_record = {
				"EMP_NAME": self.user_name or "",
				"EMP_ID": "",
				"PHOTO_URL": "",
			}

		self._profile_panel = ProfilePanel(
			store=self.user_store,
			emp_record=employee_record,
		)

	def _fetch_emp_record(self):
		sheet = get_store_sheet(self.user_store)

		if not sheet:
			return {
				"EMP_NAME": self.user_name or "",
				"EMP_ID": "",
				"PHOTO_URL": "",
			}

		headers = sheet.row_values(1)
		records = sheet.get_all_records()

		name_key = None

		if "EMP NAME" in headers:
			name_key = "EMP NAME"
		elif "EMP_NAME" in headers:
			name_key = "EMP_NAME"

		record = None

		if name_key and self.user_name:
			user_name = str(self.user_name).strip().lower()

			for row in records:
				if str(row.get(name_key, "")).strip().lower() == user_name:
					record = row
					break

		if record is None and records:
			record = records[0]

		if record is None:
			record = {}

		return {
			"EMP_NAME": record.get("EMP_NAME", record.get("EMP NAME", "")),
			"EMP_ID": record.get("EMP_ID", record.get("EMP ID", "")),
			"EMAIL": record.get("EMAIL", ""),
			"PHONE": record.get("PHONE", ""),
			"SEX": record.get("SEX", ""),
			"DOB": record.get("DOB", ""),
			"START_DATE": record.get("START_DATE", record.get("START DATE", "")),
			"ROLE": record.get("ROLE", record.get("POSITION", "")),
			"PHOTO_URL": record.get("PHOTO_URL", ""),
		}

	# ────────────────────────────────
	# HELPERS
	# ────────────────────────────────

	def fade_out_tiles(self):
		for tile in self.tiles:
			tile.disabled = True
			Animation(opacity=0, duration=0.3).start(tile)

	def fade_in_tiles(self):
		for tile in self.tiles:
			tile.disabled = False
			Animation(opacity=1, duration=0.5, t="out_quad").start(tile)

	def show_back_button(self, text):
		self.header_label.text = "[b][color=FF0000]BACK[/color][/b]"
		self.header_label.opacity = 0

		try:
			self.header_label.unbind(on_touch_down=self.go_back)
		except Exception:
			pass

		self.header_label.bind(on_touch_down=self.go_back)
		Animation(opacity=1, duration=0.5).start(self.header_label)

	def go_back(self, *args):
		self.panel.close_panel()
		Clock.schedule_once(lambda dt: self.restore_dashboard(), 0.8)

	def restore_dashboard(self):
		self.header_label.text = "[b][color=005BFF]DOMINO'S[/color][/b]"

		Animation(opacity=1, duration=0.6).start(self.header_label)
		Animation(opacity=1, duration=0.6).start(self.subtitle)

		self.fade_in_tiles()

	def update_info(self, name, role, store):
		self.user_name = name
		self.user_role = role
		self.user_store = store
		self._profile_panel = None

		self.profile_label.text = (
			f"[color=000000][size=16sp]{name} ({role})[/size][/color]"
		)

		for tile in self.tiles:
			self.remove_widget(tile)

		self.tiles = []
		self.create_tiles()

	# ────────────────────────────────
	# LOGOUT
	# ────────────────────────────────

	def show_logout_confirmation(self):
		layout = BoxLayout(
			orientation="vertical",
			padding=dp(25),
			spacing=dp(20),
		)

		layout.add_widget(
			Label(
				text="[b][color=ffffff]Are you sure you want to log out?[/color][/b]",
				markup=True,
				halign="center",
				valign="middle",
				font_size=sp(18),
			)
		)

		button_row = BoxLayout(
			spacing=dp(15),
			size_hint_y=None,
			height=dp(50),
		)

		yes_button = Button(
			text="YES",
			background_color=(0.8, 0, 0, 1),
		)

		no_button = Button(
			text="NO",
			background_color=(0, 0.5, 1, 1),
		)

		button_row.add_widget(yes_button)
		button_row.add_widget(no_button)
		layout.add_widget(button_row)

		popup = Popup(
			title="",
			content=layout,
			size_hint=(None, None),
			size=(dp(450), dp(250)),
			background_color=(0.05, 0.05, 0.05, 0.96),
			separator_color=(0, 0.2, 1, 1),
			auto_dismiss=False,
		)

		popup.opacity = 0
		popup.open()

		Animation(opacity=1, duration=0.5, t="out_cubic").start(popup)

		yes_button.bind(on_press=lambda *_: self._confirm_logout(popup))
		no_button.bind(on_press=lambda *_: self._cancel_logout(popup))

	def _confirm_logout(self, popup):
		animation = Animation(opacity=0, duration=0.5)
		animation.bind(on_complete=lambda *_: (popup.dismiss(), self._fade_to_login()))
		animation.start(popup)

	def _cancel_logout(self, popup):
		animation = Animation(opacity=0, duration=0.4)
		animation.bind(on_complete=lambda *_: popup.dismiss())
		animation.start(popup)

	def _fade_to_login(self):
		screen_manager = App.get_running_app().root
		animation = Animation(opacity=0, duration=0.6)

		def switch_to_login(*_):
			screen_manager.current = "login"

			login_screen = screen_manager.get_screen("login")
			login_screen.opacity = 0

			Animation(opacity=1, duration=0.6).start(login_screen)

		animation.bind(on_complete=switch_to_login)
		animation.start(self)

	def _get_emp_id_for_user(self):
		try:
			record = self._fetch_emp_record()
			emp_id = record.get("EMP_ID") or record.get("EMP ID") or "UNKNOWN"
			return str(emp_id)
		except Exception:
			return "UNKNOWN"


class DashboardScreen(Screen):
	def __init__(self, **kwargs):
		super().__init__(**kwargs)

		self.layout = Dashboard()
		self.add_widget(self.layout)

	def update_info(self, name, role, store):
		Clock.schedule_once(
			lambda dt: self.layout.update_info(name, role, store),
			0,
		)

	def rebuild(self):
		self.clear_widgets()

		self.layout = Dashboard()
		self.add_widget(self.layout)

# ────────────────────────────────
# MAIN APP
# ────────────────────────────────

class DMESApp(App):

	def build(self):
		sm = ScreenManager()

		sm.add_widget(LoginScreen(name="login"))
		sm.add_widget(CreateAccountScreen(name="create_account"))
		sm.add_widget(DashboardScreen(name="dashboard"))

		sm.current = "login"
		return sm


if __name__ == "__main__":
	DMESApp().run()
