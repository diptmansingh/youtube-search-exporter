"""
YouTube Search Exporter - PyQt6 Desktop Application
====================================================
A standalone desktop app for exporting YouTube search results to Excel.
Best for non-technical users - can be packaged as .exe with PyInstaller.

Usage (development):
    pip install -r requirements_pyqt.txt
    python youtube_search_exporter_pyqt.py

Usage (packaged):
    pyinstaller --onefile --windowed youtube_search_exporter_pyqt.py

Author: Diptman Singh
"""

import sys
import json
import re
import io
from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QProgressBar,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QGroupBox, QSpinBox, QTextBrowser, QDialog, QDialogButtonBox,
    QFileDialog, QStatusBar, QFrame, QCheckBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import pandas as pd

# ========================= CONFIG =========================
APP_NAME = "YouTube Search Exporter"
APP_VERSION = "1.0.0"
CONFIG_FILE = Path.home() / ".youtube_exporter_config.json"

# ========================= WORKER THREAD =========================
class ExportWorker(QThread):
    """Background worker to fetch YouTube data without freezing the UI."""
    progress = pyqtSignal(int, str)
    finished_success = pyqtSignal(object, object)
    finished_error = pyqtSignal(str)

    def __init__(self, api_key, query, max_results, order):
        super().__init__()
        self.api_key = api_key
        self.query = query
        self.max_results = max_results
        self.order = order

    def iso_duration_to_seconds(self, duration):
        match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration)
        if not match:
            return 0
        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        seconds = int(match.group(3) or 0)
        return hours * 3600 + minutes * 60 + seconds

    def format_duration(self, seconds):
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        if hours > 0:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        return f"{minutes}:{secs:02d}"

    def run(self):
        try:
            self.progress.emit(10, "Connecting to YouTube API...")
            youtube = build("youtube", "v3", developerKey=self.api_key, cache_discovery=False)

            self.progress.emit(20, f"Searching for: {self.query}...")
            search_response = youtube.search().list(
                q=self.query,
                part="snippet",
                type="video",
                order=self.order,
                maxResults=self.max_results
            ).execute()

            items = search_response.get("items", [])
            if not items:
                self.finished_error.emit("No results found. Try a different search query.")
                return

            video_ids = [item["id"]["videoId"] for item in items]
            self.progress.emit(30, f"Found {len(video_ids)} videos. Fetching details...")

            self.progress.emit(40, "Fetching video statistics...")
            video_details = {}
            for i in range(0, len(video_ids), 50):
                batch = video_ids[i:i+50]
                response = youtube.videos().list(
                    part="snippet,contentDetails,statistics",
                    id=",".join(batch)
                ).execute()
                for item in response.get("items", []):
                    vid = item["id"]
                    snippet = item.get("snippet", {})
                    stats = item.get("statistics", {})
                    content = item.get("contentDetails", {})
                    thumbs = snippet.get("thumbnails", {})
                    video_details[vid] = {
                        "title": snippet.get("title", ""),
                        "description": snippet.get("description", ""),
                        "publishedAt": snippet.get("publishedAt", ""),
                        "channelId": snippet.get("channelId", ""),
                        "channelTitle": snippet.get("channelTitle", ""),
                        "categoryId": snippet.get("categoryId", ""),
                        "duration": content.get("duration", "PT0S"),
                        "caption": content.get("caption", "false"),
                        "viewCount": stats.get("viewCount", 0),
                        "likeCount": stats.get("likeCount", 0),
                        "commentCount": stats.get("commentCount", 0),
                        "thumbnail": thumbs.get("high", thumbs.get("default", {})).get("url", "")
                    }

            self.progress.emit(60, "Fetching channel statistics...")
            channel_ids = list(set([v["channelId"] for v in video_details.values()]))
            channel_details = {}
            for i in range(0, len(channel_ids), 50):
                batch = channel_ids[i:i+50]
                response = youtube.channels().list(
                    part="snippet,statistics",
                    id=",".join(batch)
                ).execute()
                for item in response.get("items", []):
                    cid = item["id"]
                    snippet = item.get("snippet", {})
                    stats = item.get("statistics", {})
                    thumbs = snippet.get("thumbnails", {})
                    channel_details[cid] = {
                        "channelName": snippet.get("title", ""),
                        "channelDescription": snippet.get("description", ""),
                        "country": snippet.get("country", ""),
                        "subscriberCount": stats.get("subscriberCount", 0),
                        "totalViewCount": stats.get("viewCount", 0),
                        "totalVideoCount": stats.get("videoCount", 0),
                        "customUrl": snippet.get("customUrl", ""),
                        "publishedAt": snippet.get("publishedAt", ""),
                        "channelUrl": f"https://www.youtube.com/channel/{cid}",
                        "thumbnail": thumbs.get("high", thumbs.get("default", {})).get("url", "")
                    }

            self.progress.emit(80, "Building export data...")
            rows = []
            for vid in video_ids:
                if vid not in video_details:
                    continue
                v = video_details[vid]
                cid = v["channelId"]
                c = channel_details.get(cid, {})
                duration_sec = self.iso_duration_to_seconds(v["duration"])

                desc = v["description"]
                if len(desc) > 500:
                    desc = desc[:500] + "..."

                c_desc = c.get("channelDescription", "")
                if len(c_desc) > 300:
                    c_desc = c_desc[:300] + "..."

                rows.append({
                    "Video URL": f"https://www.youtube.com/watch?v={vid}",
                    "Video Title": v["title"],
                    "Video Description": desc,
                    "Upload Date": v["publishedAt"][:10] if v["publishedAt"] else "",
                    "Upload DateTime": v["publishedAt"],
                    "Duration (ISO)": v["duration"],
                    "Duration (Seconds)": duration_sec,
                    "Duration (Formatted)": self.format_duration(duration_sec),
                    "Has Captions": v["caption"],
                    "Category ID": v["categoryId"],
                    "Thumbnail URL": v["thumbnail"],
                    "Video Views": int(v["viewCount"]) if v["viewCount"] else 0,
                    "Video Likes": int(v["likeCount"]) if v["likeCount"] else 0,
                    "Video Comments": int(v["commentCount"]) if v["commentCount"] else 0,
                    "Channel Name": c.get("channelName", v["channelTitle"]),
                    "Channel ID": cid,
                    "Channel URL": c.get("channelUrl", f"https://www.youtube.com/channel/{cid}"),
                    "Custom Channel URL": f"https://www.youtube.com/{c.get('customUrl', '')}" if c.get("customUrl") else "",
                    "Channel Description": c_desc,
                    "Channel Country": c.get("country", ""),
                    "Channel Created": c.get("publishedAt", "")[:10] if c.get("publishedAt") else "",
                    "Channel Subscribers": int(c.get("subscriberCount", 0)) if c.get("subscriberCount") else 0,
                    "Channel Total Views": int(c.get("totalViewCount", 0)) if c.get("totalViewCount") else 0,
                    "Channel Total Videos": int(c.get("totalVideoCount", 0)) if c.get("totalVideoCount") else 0,
                    "Channel Thumbnail URL": c.get("thumbnail", "")
                })

            df = pd.DataFrame(rows)

            self.progress.emit(90, "Creating Excel file...")
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine="openpyxl") as writer:
                df.to_excel(writer, sheet_name="Search Results", index=False)
                worksheet = writer.sheets["Search Results"]
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if cell.value:
                                max_length = max(max_length, len(str(cell.value)))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 60)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
            output.seek(0)
            excel_bytes = output.getvalue()

            self.progress.emit(100, "Done!")
            self.finished_success.emit(df, excel_bytes)

        except HttpError as e:
            error_code = e.resp.status
            error_msg = str(e)
            if error_code == 400:
                self.finished_error.emit("Invalid API Key or Bad Request.\nPlease check your API key and try again.")
            elif error_code == 403:
                if "quota" in error_msg.lower() or "exceeded" in error_msg.lower():
                    self.finished_error.emit(
                        "Quota Exceeded! You have used your daily limit.\n"
                        "Quota resets at midnight Pacific Time (PT).\n"
                        "You get ~100 searches and 10,000 units per day."
                    )
                else:
                    self.finished_error.emit(
                        "Access Forbidden. Your API key may not have\n"
                        "YouTube Data API v3 enabled, or it has been restricted."
                    )
            else:
                self.finished_error.emit(f"API Error ({error_code}): {error_msg}")
        except Exception as e:
            self.finished_error.emit(f"Unexpected Error: {str(e)}\n\nPlease check your internet connection and try again.")


# ========================= HELP DIALOG =========================
class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("How to Get a YouTube API Key")
        self.setMinimumSize(550, 400)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        text = QTextBrowser()
        text.setReadOnly(True)
        text.setHtml("""
        <h2>How to Get a YouTube Data API v3 Key</h2>
        <p><b>Step 1:</b> Go to <a href="https://console.cloud.google.com/">Google Cloud Console</a></p>
        <p><b>Step 2:</b> Create a new project (or select an existing one)</p>
        <p><b>Step 3:</b> Navigate to <b>APIs &amp; Services &gt; Library</b></p>
        <p><b>Step 4:</b> Search for <b>YouTube Data API v3</b> and click <b>Enable</b></p>
        <p><b>Step 5:</b> Go to <b>Credentials &gt; Create Credentials &gt; API Key</b></p>
        <p><b>Step 6:</b> Copy the key and paste it into this app</p>
        <br>
        <h3>Quota &amp; Limitations</h3>
        <ul>
        <li>~100 searches per day (since June 2026)</li>
        <li>50 results max per search</li>
        <li>10,000 units/day for video/channel details</li>
        <li>Quota resets at midnight Pacific Time (PT)</li>
        <li>Some channels hide subscriber counts (shows 0)</li>
        </ul>
        <br>
        <p><i>Your API key is stored only on your computer and is never sent to any external server.</i></p>
        """)
        text.setOpenExternalLinks(True)
        layout.addWidget(text)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)


# ========================= ABOUT DIALOG =========================
class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"About {APP_NAME}")
        self.setFixedSize(400, 250)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel(APP_NAME)
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        version = QLabel(f"Version {APP_VERSION}")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)

        desc = QLabel(
            "Export YouTube search results to Excel with full metadata.\n"
            "Each user brings their own API key for privacy and quota management."
        )
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        layout.addWidget(desc)

        layout.addStretch()

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)


# ========================= MAIN WINDOW =========================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(1100, 750)
        self.worker = None
        self.current_df = None
        self.current_excel = None
        self.load_settings()
        self.setup_ui()

    def load_settings(self):
        self.saved_api_key = ""
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, "r") as f:
                    config = json.load(f)
                    self.saved_api_key = config.get("api_key", "")
            except:
                pass

    def save_settings(self, api_key):
        try:
            with open(CONFIG_FILE, "w") as f:
                json.dump({"api_key": api_key}, f)
        except:
            pass

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        header = QLabel("YouTube Search Exporter")
        header_font = QFont()
        header_font.setPointSize(22)
        header_font.setBold(True)
        header.setFont(header_font)
        header.setStyleSheet("color: #FF0000;")
        main_layout.addWidget(header)

        subtitle = QLabel("Export YouTube search results to Excel with full metadata. Each user brings their own API key.")
        subtitle.setStyleSheet("color: #666; font-size: 13px;")
        main_layout.addWidget(subtitle)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: #ddd;")
        main_layout.addWidget(line)

        input_group = QGroupBox("Search Settings")
        input_layout = QVBoxLayout(input_group)

        api_layout = QHBoxLayout()
        api_label = QLabel("YouTube API Key:")
        api_label.setMinimumWidth(120)
        api_layout.addWidget(api_label)

        self.api_input = QLineEdit()
        self.api_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_input.setPlaceholderText("Paste your YouTube Data API v3 key here")
        if self.saved_api_key:
            self.api_input.setText(self.saved_api_key)
        api_layout.addWidget(self.api_input)

        self.show_key_btn = QPushButton("Show")
        self.show_key_btn.setCheckable(True)
        self.show_key_btn.setMaximumWidth(60)
        self.show_key_btn.toggled.connect(self.toggle_key_visibility)
        api_layout.addWidget(self.show_key_btn)

        input_layout.addLayout(api_layout)

        query_layout = QHBoxLayout()
        query_label = QLabel("Search Query:")
        query_label.setMinimumWidth(120)
        query_layout.addWidget(query_label)

        self.query_input = QLineEdit()
        self.query_input.setPlaceholderText("e.g., machine learning tutorial")
        query_layout.addWidget(self.query_input)

        input_layout.addLayout(query_layout)

        options_layout = QHBoxLayout()

        max_label = QLabel("Max Results:")
        options_layout.addWidget(max_label)
        self.max_spin = QSpinBox()
        self.max_spin.setRange(5, 50)
        self.max_spin.setValue(25)
        self.max_spin.setSingleStep(5)
        options_layout.addWidget(self.max_spin)

        options_layout.addSpacing(20)

        order_label = QLabel("Sort By:")
        options_layout.addWidget(order_label)
        self.order_combo = QComboBox()
        self.order_combo.addItems(["Relevance", "Date", "Rating", "View Count", "Title"])
        self.order_combo.setCurrentText("Relevance")
        options_layout.addWidget(self.order_combo)

        options_layout.addStretch()

        self.save_key_check = QCheckBox("Remember my API key (saved locally)")
        self.save_key_check.setChecked(True)
        options_layout.addWidget(self.save_key_check)

        input_layout.addLayout(options_layout)
        main_layout.addWidget(input_group)

        btn_layout = QHBoxLayout()

        self.export_btn = QPushButton("Export to Excel")
        self.export_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF0000;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding: 10px 30px;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #CC0000; }
            QPushButton:disabled { background-color: #999; }
        """)
        self.export_btn.setMinimumHeight(45)
        self.export_btn.clicked.connect(self.start_export)
        btn_layout.addWidget(self.export_btn)

        self.help_btn = QPushButton("How to Get API Key")
        self.help_btn.setMinimumHeight(45)
        self.help_btn.clicked.connect(self.show_help)
        btn_layout.addWidget(self.help_btn)

        self.about_btn = QPushButton("About")
        self.about_btn.setMinimumHeight(45)
        self.about_btn.clicked.connect(self.show_about)
        btn_layout.addWidget(self.about_btn)

        main_layout.addLayout(btn_layout)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #ccc;
                border-radius: 5px;
                text-align: center;
                height: 25px;
            }
            QProgressBar::chunk {
                background-color: #FF0000;
                border-radius: 5px;
            }
        """)
        main_layout.addWidget(self.progress_bar)

        self.status_label = QLabel("Ready. Enter your API key and search query to begin.")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("color: #666; font-size: 12px;")
        main_layout.addWidget(self.status_label)

        results_group = QGroupBox("Results Preview")
        results_layout = QVBoxLayout(results_group)

        self.results_table = QTableWidget()
        self.results_table.setColumnCount(6)
        self.results_table.setHorizontalHeaderLabels([
            "Video Title", "Channel", "Upload Date", "Views", "Subscribers", "Duration"
        ])
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.results_table.setAlternatingRowColors(True)
        self.results_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.results_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        results_layout.addWidget(self.results_table)

        main_layout.addWidget(results_group)

        self.download_btn = QPushButton("Save Excel File")
        self.download_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding: 10px 30px;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #218838; }
        """)
        self.download_btn.setMinimumHeight(45)
        self.download_btn.setVisible(False)
        self.download_btn.clicked.connect(self.save_excel)
        main_layout.addWidget(self.download_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

    def toggle_key_visibility(self, checked):
        if checked:
            self.api_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.show_key_btn.setText("Hide")
        else:
            self.api_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.show_key_btn.setText("Show")

    def start_export(self):
        api_key = self.api_input.text().strip()
        query = self.query_input.text().strip()
        max_results = self.max_spin.value()
        order_map = {
            "Relevance": "relevance",
            "Date": "date",
            "Rating": "rating",
            "View Count": "viewCount",
            "Title": "title"
        }
        order = order_map[self.order_combo.currentText()]

        if not api_key:
            QMessageBox.warning(self, "Missing API Key", "Please enter your YouTube Data API v3 key.")
            return
        if not query:
            QMessageBox.warning(self, "Missing Query", "Please enter a search query.")
            return

        if self.save_key_check.isChecked():
            self.save_settings(api_key)
        else:
            if CONFIG_FILE.exists():
                CONFIG_FILE.unlink()

        self.export_btn.setEnabled(False)
        self.download_btn.setVisible(False)
        self.progress_bar.setValue(0)
        self.results_table.setRowCount(0)
        self.status_label.setText("Working...")

        self.worker = ExportWorker(api_key, query, max_results, order)
        self.worker.progress.connect(self.update_progress)
        self.worker.finished_success.connect(self.on_success)
        self.worker.finished_error.connect(self.on_error)
        self.worker.start()

    def update_progress(self, value, message):
        self.progress_bar.setValue(value)
        self.status_label.setText(message)
        self.status_bar.showMessage(message)

    def on_success(self, df, excel_bytes):
        self.current_df = df
        self.current_excel = excel_bytes

        self.results_table.setRowCount(len(df))
        display_cols = ["Video Title", "Channel Name", "Upload Date", "Video Views", "Channel Subscribers", "Duration (Formatted)"]

        for i, row in df.iterrows():
            for j, col in enumerate(display_cols):
                val = str(row.get(col, ""))
                item = QTableWidgetItem(val)
                if col in ["Video Views", "Channel Subscribers"]:
                    item.setData(Qt.ItemDataRole.DisplayRole, int(row.get(col, 0)))
                self.results_table.setItem(i, j, item)

        self.download_btn.setVisible(True)

        search_cost = 100
        video_batches = (len(df) + 49) // 50
        channel_ids = df["Channel ID"].unique()
        channel_batches = (len(channel_ids) + 49) // 50
        total_quota = search_cost + video_batches + channel_batches

        self.status_label.setText(
            f"Success! Exported {len(df)} videos from {len(channel_ids)} channels. "
            f"Quota used: {total_quota} units."
        )
        self.status_bar.showMessage(f"Ready | Last export: {len(df)} rows")
        self.export_btn.setEnabled(True)

    def on_error(self, error_msg):
        self.status_label.setText(f"Error: {error_msg}")
        self.status_bar.showMessage("Error occurred")
        QMessageBox.critical(self, "Export Failed", error_msg)
        self.export_btn.setEnabled(True)
        self.progress_bar.setValue(0)

    def save_excel(self):
        if not self.current_excel:
            return

        query = self.query_input.text().strip().replace(" ", "_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"youtube_search_{query}_{timestamp}.xlsx"

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Excel File", default_name,
            "Excel Files (*.xlsx);;All Files (*)"
        )

        if file_path:
            try:
                with open(file_path, "wb") as f:
                    f.write(self.current_excel)
                QMessageBox.information(self, "Saved", f"File saved successfully to:\n{file_path}")
                self.status_bar.showMessage(f"Saved: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Save Error", f"Could not save file:\n{str(e)}")

    def show_help(self):
        dialog = HelpDialog(self)
        dialog.exec()

    def show_about(self):
        dialog = AboutDialog(self)
        dialog.exec()

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.terminate()
            self.worker.wait()
        event.accept()


# ========================= MAIN =========================
def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    font = QFont("Segoe UI", 10)
    app.setFont(font)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
